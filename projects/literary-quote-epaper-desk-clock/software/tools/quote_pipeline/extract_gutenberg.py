#!/usr/bin/env python3
"""
QuoteClock Phase 2 — Offline Public Domain Time-Quote Extractor (EN Gutenberg + ZH Classics).

Parses local plain-text Public Domain books and extracts sentences containing explicit
clock or traditional-time expressions into QuoteClock JSON format so makers can expand
beyond the built-in curated corpus toward full 1,440-minute exact coverage.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

EN_HOURS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
}

EN_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(quarter\s+past\s+(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve))\b", re.IGNORECASE), "q_past"),
    (re.compile(r"\b(quarter\s+to\s+(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve))\b", re.IGNORECASE), "q_to"),
    (re.compile(r"\b(half[- ]past\s+(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve))\b", re.IGNORECASE), "half"),
    (re.compile(r"\b((one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s+o['’]clock)\b", re.IGNORECASE), "oclock"),
    (re.compile(r"\b(midnight)\b", re.IGNORECASE), "midnight"),
    (re.compile(r"\b(noon|midday)\b", re.IGNORECASE), "noon"),
]

ZH_TIME_MAP: list[tuple[str, int, int]] = [
    ("夜半", 0, 0), ("子夜", 0, 30), ("子时", 23, 30),
    ("三更", 1, 0), ("四更", 2, 30), ("五更", 3, 0),
    ("鸡鸣", 3, 30), ("寅时", 4, 30), ("拂晓", 5, 0),
    ("破晓", 5, 30), ("清晨", 6, 30), ("日出", 7, 30),
    ("辰时", 8, 30), ("巳时", 9, 30), ("正午", 12, 0),
    ("日中", 12, 0), ("未时", 14, 0), ("申时", 15, 30),
    ("残阳", 17, 0), ("夕阳", 17, 30), ("黄昏", 18, 0),
    ("日暮", 18, 15), ("初更", 20, 0), ("二更", 21, 30),
]


def extract_en_quotes(text: str, title: str, author: str, year: int, source: str) -> list[dict]:
    sentences = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text.strip()))
    found: list[dict] = []
    seen: set[tuple[int, int]] = set()
    for sent in sentences:
        if not (25 <= len(sent) <= 180):
            continue
        for pat, kind in EN_PATTERNS:
            m = pat.search(sent)
            if not m:
                continue
            phrase = m.group(1)
            if kind == "midnight":
                h, mn = 0, 0
            elif kind == "noon":
                h, mn = 12, 0
            else:
                hr_word = m.group(2).lower()
                h = EN_HOURS[hr_word]
                if kind == "oclock":
                    mn = 0
                elif kind == "half":
                    mn = 30
                elif kind == "q_past":
                    mn = 15
                else:  # quarter to X
                    h = (h - 1) if h > 1 else 12
                    mn = 45
                if h == 12:
                    h = 12
            if (h, mn) not in seen:
                seen.add((h, mn))
                found.append({
                    "hour": h,
                    "minute": mn,
                    "time_phrase": phrase,
                    "quote": sent,
                    "title": title,
                    "author": author,
                    "year": year,
                    "source": source,
                    "pd_verified": year <= 1926,
                })
            break
    return found


def extract_zh_quotes(text: str, title: str, author: str, year: int, source: str) -> list[dict]:
    clauses = re.split(r"(?<=[。！？])", re.sub(r"\s+", "", text.strip()))
    found: list[dict] = []
    seen: set[tuple[int, int]] = set()
    for sent in clauses:
        if not (10 <= len(sent) <= 80):
            continue
        for phrase, h, mn in ZH_TIME_MAP:
            if phrase in sent and (h, mn) not in seen:
                seen.add((h, mn))
                found.append({
                    "hour": h,
                    "minute": mn,
                    "time_phrase": phrase,
                    "quote": sent,
                    "title": title,
                    "author": author,
                    "year": year,
                    "source": source,
                    "pd_verified": year <= 1926,
                })
                break
    return found


def main() -> None:
    ap = argparse.ArgumentParser(description="Extract Public Domain time quotes from local plain-text books.")
    ap.add_argument("input_txt", type=Path)
    ap.add_argument("--lang", choices=["en", "zh"], required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--author", required=True)
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--source", default="Public Domain Local Text")
    ap.add_argument("-o", "--output", type=Path, required=True)
    args = ap.parse_args()

    text = args.input_txt.read_text(encoding="utf-8")
    quotes = (
        extract_en_quotes(text, args.title, args.author, args.year, args.source)
        if args.lang == "en"
        else extract_zh_quotes(text, args.title, args.author, args.year, args.source)
    )
    payload = {
        "pack_id": f"extracted-{args.lang}",
        "pack_name": f"{args.title} ({args.author})",
        "lang": args.lang,
        "quotes": quotes,
    }
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Extracted {len(quotes)} quotes -> {args.output}")


if __name__ == "__main__":
    main()
