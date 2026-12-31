"""Tests for ZeroVault checksummed recovery phrase engine."""

from __future__ import annotations

import pytest

from zerovault_cli.recovery import (
    WORDLIST_256,
    generate_recovery_phrase,
    recovery_phrase_to_pin_material,
    verify_recovery_phrase,
)


@pytest.mark.parametrize("words", [12, 16])
def test_generate_and_verify_phrase(words: int) -> None:
    phrase = generate_recovery_phrase(words)
    assert len(phrase.split()) == words
    ok, msg = verify_recovery_phrase(phrase)
    assert ok is True
    assert "checksum OK" in msg

    # Case-insensitive & extra whitespace tolerant
    ok2, _ = verify_recovery_phrase("  " + phrase.upper().replace(" ", "   ") + " ")
    assert ok2 is True

    # Deterministic key derivation
    k1 = recovery_phrase_to_pin_material(phrase)
    k2 = recovery_phrase_to_pin_material(phrase.upper())
    assert len(k1) == 32 and k1 == k2


def test_corrupted_phrase_detected() -> None:
    phrase = generate_recovery_phrase(12)
    parts = phrase.split()

    # Replace first word with a different valid word -> checksum must catch it
    replacement = WORDLIST_256[0] if parts[0] != WORDLIST_256[0] else WORDLIST_256[1]
    corrupted = " ".join([replacement] + parts[1:])
    ok, msg = verify_recovery_phrase(corrupted)
    assert ok is False
    assert "Checksum mismatch" in msg

    # Unknown word
    ok_unk, msg_unk = verify_recovery_phrase(" ".join(["notaword"] + parts[1:]))
    assert ok_unk is False
    assert "Unknown word" in msg_unk

    # Wrong length
    ok_len, _ = verify_recovery_phrase(" ".join(parts[:8]))
    assert ok_len is False
