#!/usr/bin/env python3
"""
QuoteClock Phase 2 — Public Domain Quote Corpus Validator & Compact Offline Binary (.qbin) Builder.

Binary layout (little-endian, QCLK v1):
  Header (32 bytes):
    4s  magic            = b"QCLK"
    H   version          = 1
    H   flags            = 0
    I   quote_count      = total stored quote records
    I   en_table_offset  = 32
    I   zh_table_offset  = 32 + 1440 * 8
    I   data_offset      = 32 + 2880 * 8
    I   payload_crc32    = zlib.crc32(bytes[32:])
    I   reserved         = 0

  MinuteIndex[2][1440] (each entry 8 bytes = "<IHBB"):
    I   record_offset    = byte offset from start of file to QuoteRecord
    H   record_len       = byte length of QuoteRecord
    B   match_quality    = 0 (exact minute), 1 (nearest within 15 min), 2 (same hour / nearest)
    B   reserved         = 0

  QuoteRecord (16-byte fixed header "<BBBBHHHHHH" + UTF-8 strings):
    B   hour             (0..23)
    B   minute           (0..59)
    B   lang             (0=en, 1=zh)
    B   reserved         (0)
    H   hl_start_byte    (UTF-8 byte offset of time_phrase inside quote; 0xFFFF if none)
    H   hl_len_byte      (UTF-8 byte length of time_phrase)
    H   quote_len        (UTF-8 byte length of quote)
    H   title_len        (UTF-8 byte length of title)
    H   author_len       (UTF-8 byte length of author)
    H   pad              (0)
    bytes quote_utf8 + title_utf8 + author_utf8
"""

from __future__ import annotations

import json
import struct
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
BUILT_DIR = DATA_DIR / "built"

HEADER_FMT = "<4sHHIIIIII"
HEADER_SIZE = struct.calcsize(HEADER_FMT)
INDEX_FMT = "<IHBB"
INDEX_SIZE = struct.calcsize(INDEX_FMT)
RECORD_HDR_FMT = "<BBBBHHHHHH"
RECORD_HDR_SIZE = struct.calcsize(RECORD_HDR_FMT)

assert HEADER_SIZE == 32
assert INDEX_SIZE == 8
assert RECORD_HDR_SIZE == 16

LANG_TO_ID = {"en": 0, "zh": 1}
ID_TO_LANG = {0: "en", 1: "zh"}


def validate_quote(q: dict, lang: str, require_pd: bool = True) -> list[str]:
    errs: list[str] = []
    h, m = q.get("hour"), q.get("minute")
    if not isinstance(h, int) or not (0 <= h <= 23):
        errs.append(f"Invalid hour: {h}")
    if not isinstance(m, int) or not (0 <= m <= 59):
        errs.append(f"Invalid minute: {m}")
    quote = q.get("quote", "")
    tp = q.get("time_phrase", "")
    if not isinstance(quote, str) or len(quote.strip()) < 6:
        errs.append("Quote text missing or too short")
    if tp and tp.lower() not in quote.lower():
        errs.append(f"time_phrase '{tp}' not found verbatim in quote '{quote[:48]}...'")
    if not q.get("title") or not q.get("author"):
        errs.append("Missing title or author")
    if require_pd:
        if q.get("pd_verified") is not True:
            errs.append(f"Quote '{q.get('title')}' missing pd_verified=true")
        yr = q.get("year")
        if not isinstance(yr, int) or yr > 1926:
            errs.append(f"Quote '{q.get('title')}' year={yr} exceeds 1926 Public Domain cutoff")
    return errs


def find_highlight_utf8_span(quote: str, time_phrase: str) -> tuple[int, int]:
    if not time_phrase:
        return 0xFFFF, 0
    idx = quote.find(time_phrase)
    if idx < 0:
        idx = quote.lower().find(time_phrase.lower())
    if idx < 0:
        return 0xFFFF, 0
    start_b = len(quote[:idx].encode("utf-8"))
    len_b = len(quote[idx : idx + len(time_phrase)].encode("utf-8"))
    return start_b, len_b


def pack_record(q: dict, lang: str) -> bytes:
    quote_b = q["quote"].encode("utf-8")
    title_b = q["title"].encode("utf-8")
    author_b = q["author"].encode("utf-8")
    hl_start, hl_len = find_highlight_utf8_span(q["quote"], q.get("time_phrase", ""))
    hdr = struct.pack(
        RECORD_HDR_FMT,
        q["hour"],
        q["minute"],
        LANG_TO_ID[lang],
        0,
        hl_start,
        hl_len,
        len(quote_b),
        len(title_b),
        len(author_b),
        0,
    )
    return hdr + quote_b + title_b + author_b


def circular_minute_distance(m1: int, m2: int) -> int:
    diff = abs(m1 - m2)
    return min(diff, 1440 - diff)


def build_qbin(en_path: Path, zh_path: Path, out_qbin: Path, out_stats: Path | None = None) -> dict:
    en_pack = json.loads(en_path.read_text(encoding="utf-8"))
    zh_pack = json.loads(zh_path.read_text(encoding="utf-8"))

    all_errors: list[str] = []
    for lang, pack in (("en", en_pack), ("zh", zh_pack)):
        for idx, q in enumerate(pack["quotes"]):
            for err in validate_quote(q, lang, require_pd=True):
                all_errors.append(f"[{lang}#{idx}] {err}")
    if all_errors:
        raise ValueError("Quote corpus validation failed:\n" + "\n".join(all_errors))

    en_table_offset = HEADER_SIZE
    zh_table_offset = en_table_offset + 1440 * INDEX_SIZE
    data_offset = zh_table_offset + 1440 * INDEX_SIZE

    records_blob = bytearray()
    record_locs: dict[str, list[tuple[int, int, int]]] = {"en": [], "zh": []}  # (minute_of_day, offset, length)

    for lang, pack in (("en", en_pack), ("zh", zh_pack)):
        for q in pack["quotes"]:
            rec = pack_record(q, lang)
            off = data_offset + len(records_blob)
            records_blob.extend(rec)
            mod = q["hour"] * 60 + q["minute"]
            record_locs[lang].append((mod, off, len(rec)))

    # Build O(1) 1440-minute index per language
    tables = bytearray()
    quality_counts: dict[str, dict[str, int]] = {}
    for lang in ("en", "zh"):
        locs = record_locs[lang]
        q_cnt = {"exact": 0, "near_15m": 0, "hour_slot": 0}
        for mod in range(1440):
            # Prefer exact minute, else nearest previous/closest quote within same hour/window
            best = min(locs, key=lambda item: (circular_minute_distance(mod, item[0]), item[0]))
            dist = circular_minute_distance(mod, best[0])
            if dist == 0:
                qual = 0
                q_cnt["exact"] += 1
            elif dist <= 15:
                qual = 1
                q_cnt["near_15m"] += 1
            else:
                qual = 2
                q_cnt["hour_slot"] += 1
            tables.extend(struct.pack(INDEX_FMT, best[1], best[2], qual, 0))
        quality_counts[lang] = q_cnt

    payload = bytes(tables) + bytes(records_blob)
    crc32 = zlib.crc32(payload) & 0xFFFFFFFF
    total_quotes = len(en_pack["quotes"]) + len(zh_pack["quotes"])

    header = struct.pack(
        HEADER_FMT,
        b"QCLK",
        1,
        0,
        total_quotes,
        en_table_offset,
        zh_table_offset,
        data_offset,
        crc32,
        0,
    )
    qbin_bytes = header + payload
    out_qbin.parent.mkdir(parents=True, exist_ok=True)
    out_qbin.write_bytes(qbin_bytes)

    stats = {
        "ok": True,
        "format": "QCLK v1",
        "size_bytes": len(qbin_bytes),
        "crc32": f"0x{crc32:08x}",
        "total_quotes": total_quotes,
        "en_quotes": len(en_pack["quotes"]),
        "zh_quotes": len(zh_pack["quotes"]),
        "minutes_covered_en": 1440,
        "minutes_covered_zh": 1440,
        "quality_breakdown": quality_counts,
        "pd_verified_all": True,
    }
    if out_stats is not None:
        out_stats.write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return stats


def lookup_minute(qbin_bytes: bytes, lang: str, hour: int, minute: int) -> dict:
    """O(1) lookup identical to ESP32-C3 C firmware quote_store.c."""
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Invalid time {hour}:{minute}")
    magic, version, _flags, _qcnt, en_off, zh_off, _data_off, crc32, _res = struct.unpack_from(HEADER_FMT, qbin_bytes, 0)
    if magic != b"QCLK" or version != 1:
        raise ValueError("Invalid QCLK header")
    actual_crc = zlib.crc32(qbin_bytes[HEADER_SIZE:]) & 0xFFFFFFFF
    if actual_crc != crc32:
        raise ValueError(f"CRC32 mismatch: expected 0x{crc32:08x}, got 0x{actual_crc:08x}")

    table_off = en_off if lang == "en" else zh_off
    mod = hour * 60 + minute
    rec_off, rec_len, match_quality, _ = struct.unpack_from(INDEX_FMT, qbin_bytes, table_off + mod * INDEX_SIZE)
    rec = qbin_bytes[rec_off : rec_off + rec_len]
    rh, rm, rlang, _, hl_start, hl_len, qlen, tlen, alen, _ = struct.unpack_from(RECORD_HDR_FMT, rec, 0)
    pos = RECORD_HDR_SIZE
    quote_b = rec[pos : pos + qlen]
    pos += qlen
    title_b = rec[pos : pos + tlen]
    pos += tlen
    author_b = rec[pos : pos + alen]
    hl_phrase = ""
    if hl_start != 0xFFFF and hl_len > 0:
        hl_phrase = quote_b[hl_start : hl_start + hl_len].decode("utf-8")
    return {
        "requested_time": f"{hour:02d}:{minute:02d}",
        "record_hour": rh,
        "record_minute": rm,
        "lang": ID_TO_LANG[rlang],
        "match_quality": match_quality,
        "hl_start_byte": hl_start,
        "hl_len_byte": hl_len,
        "time_phrase": hl_phrase,
        "quote": quote_b.decode("utf-8"),
        "title": title_b.decode("utf-8"),
        "author": author_b.decode("utf-8"),
    }


def main() -> None:
    stats = build_qbin(
        DATA_DIR / "quotes_curated_en.json",
        DATA_DIR / "quotes_curated_zh.json",
        BUILT_DIR / "quoteclock.qbin",
        BUILT_DIR / "quote_stats.json",
    )
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
