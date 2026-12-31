#!/usr/bin/env python3
"""Check that the QEMU console log contains the expected behaviour, in order."""
import re
import sys
from pathlib import Path

EXPECT = [
    ("first boot enters pairing", r"link state 0 -> 1"),
    ("discoverable while pairing", r"visibility connectable=1 discoverable=1"),
    ("runs without a display", r"running, \d+ bytes heap free"),
    ("phone connects", r"link state 1 -> 3"),
    ("hidden while connected", r"visibility connectable=0 discoverable=0"),
    ("full-scale audio reaches I2S", r"SCRIPT i2s bytes \d{6,} peak 1310720000"),
    ("volume key is reported to the phone", r"volume report 119"),
    ("PLAY sends play", r"fake: key 0"),
    ("NEXT", r"fake: key 2"),
    ("PREV", r"fake: key 3"),
    ("link loss starts searching", r"link state 3 -> 2"),
    ("reconnect attempt 1", r"call 1 to 02:55"),
    ("reconnect attempt 2", r"call 2 to 02:55"),
    ("reconnect attempt 3", r"call 3 to 02:55"),
    ("reconnected", r"link state 2 -> 3"),
    ("low battery detected", r"battery \d+ mV, \d+ %, state 0 -> 1"),
    ("empty cell shuts down", r"cell empty"),
    ("deep sleep", r"entering deep sleep"),
]
CRASH = r"Guru Meditation|abort\(\)|assert failed|Backtrace:|task_wdt|ESP_ERROR_CHECK failed|stack overflow"


def main(path):
    log = Path(path).read_text(encoding="utf-8", errors="replace")
    pos = failed = 0
    for name, pattern in EXPECT:
        m = re.compile(pattern).search(log, pos)
        print(("ok    " if m else "FAIL  ") + name)
        if m:
            pos = m.start() + 1
        failed += not m
    crash = re.search(CRASH, log)
    print("FAIL  crash: " + crash.group() if crash else "ok    no crash, abort or watchdog")
    return failed + bool(crash)


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
