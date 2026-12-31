from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools" / "quote_pipeline"))

from build_qbin import build_qbin, lookup_minute, validate_quote
from extract_gutenberg import extract_en_quotes, extract_zh_quotes


def test_curated_corpus_strict_public_domain_and_phrase_verbatim() -> None:
    for lang, fname in (("en", "quotes_curated_en.json"), ("zh", "quotes_curated_zh.json")):
        pack = json.loads((REPO_ROOT / "data" / fname).read_text(encoding="utf-8"))
        assert len(pack["quotes"]) >= 50
        hours_seen = set()
        for q in pack["quotes"]:
            errs = validate_quote(q, lang, require_pd=True)
            assert errs == [], f"{lang} quote error: {errs}"
            hours_seen.add(q["hour"])
        # Every hour 0..23 must have at least one curated quote
        assert hours_seen == set(range(24)), f"{lang} missing hours: {set(range(24)) - hours_seen}"


def test_qbin_build_and_full_1440_minute_lookup(tmp_path: Path) -> None:
    out_qbin = tmp_path / "quoteclock.qbin"
    stats = build_qbin(
        REPO_ROOT / "data" / "quotes_curated_en.json",
        REPO_ROOT / "data" / "quotes_curated_zh.json",
        out_qbin,
    )
    assert stats["ok"] is True
    assert stats["minutes_covered_en"] == 1440
    assert stats["minutes_covered_zh"] == 1440

    raw = out_qbin.read_bytes()
    # Verify exact Phase 1 hero quote at 12:00 EN
    q12 = lookup_minute(raw, "en", 12, 0)
    assert q12["match_quality"] == 0
    assert q12["author"] == "Virginia Woolf"
    assert q12["title"] == "Mrs. Dalloway"
    assert q12["time_phrase"] == "twelve o'clock"
    assert "twelve o'clock" in q12["quote"]

    # Verify exact midnight quote in ZH
    q00 = lookup_minute(raw, "zh", 0, 0)
    assert q00["match_quality"] == 0
    assert q00["time_phrase"] == "夜半"
    assert "寒山寺" in q00["quote"]

    # Exhaustively verify all 1440 minutes in both languages resolve cleanly
    for lang in ("en", "zh"):
        for mod in range(1440):
            h, m = divmod(mod, 60)
            rec = lookup_minute(raw, lang, h, m)
            assert rec["quote"]
            assert rec["time_phrase"]
            assert rec["time_phrase"].lower() in rec["quote"].lower()


def test_qbin_detects_corrupted_crc32(tmp_path: Path) -> None:
    out_qbin = tmp_path / "corrupt.qbin"
    build_qbin(
        REPO_ROOT / "data" / "quotes_curated_en.json",
        REPO_ROOT / "data" / "quotes_curated_zh.json",
        out_qbin,
    )
    buf = bytearray(out_qbin.read_bytes())
    buf[-1] ^= 0xFF
    with pytest.raises(ValueError, match="CRC32 mismatch"):
        lookup_minute(bytes(buf), "en", 12, 0)


def test_offline_gutenberg_and_zh_extractors() -> None:
    sample_en = (
        "The hall fell silent as the clock struck nine o'clock across the courtyard. "
        "By half-past ten the carriage departed into the autumn mist."
    )
    en_out = extract_en_quotes(sample_en, "Sample Novel", "Jane Doe", 1899, "PD Test")
    assert len(en_out) == 2
    assert (en_out[0]["hour"], en_out[0]["minute"]) == (9, 0)
    assert (en_out[1]["hour"], en_out[1]["minute"]) == (10, 30)

    sample_zh = "姑苏城外寒山寺，夜半钟声到客船。一道残阳铺水中，半江瑟瑟半江红。"
    zh_out = extract_zh_quotes(sample_zh, "唐诗合集", "张继等", 760, "全唐诗")
    assert len(zh_out) == 2
    assert zh_out[0]["time_phrase"] == "夜半"
    assert zh_out[1]["time_phrase"] == "残阳"
