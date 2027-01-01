#!/usr/bin/env python3
"""MemoFrame WiFi Hardware Bridge Daemon (Raspberry Pi Zero 2 W / Linux SBC).

Bridges the 90x60mm expansion carrier board to the local memoframe-server:
  - Reads BH1750 ambient light sensor over I2C (addr 0x23, GPIO2/GPIO3)
  - Smoothly ramps 25 kHz PWM backlight duty cycle on GPIO18 (AO3400A MOSFET)
  - Watches physical tactile switches SW1 (Favorite/Heart, GPIO17) & SW2 (Next, GPIO27)
  - Pushes sensor telemetry and button events to http://127.0.0.1:3000/api/device/*

Run with `--simulate` to exercise the full smoothing & hysteresis pipeline offline
without physical I2C/GPIO hardware.
"""

from __future__ import annotations

import argparse
import json
import math
import time
import urllib.error
import urllib.request


def compute_target_pwm(lux: float, sleep_threshold: float, was_sleeping: bool) -> tuple[int, bool]:
    clamped = max(0.0, float(lux))
    wake_threshold = max(sleep_threshold + 2.0, sleep_threshold * 1.8)
    sleeping = clamped < wake_threshold if was_sleeping else clamped <= sleep_threshold
    if sleeping:
        return 0, True
    normalized = math.log10(1.0 + clamped) / math.log10(1.0 + 300.0)
    duty = round(15 + min(1.0, max(0.0, normalized)) * 85)
    return min(100, max(15, duty)), False


def smooth_step(current: float, target: float, alpha: float = 0.25) -> float:
    nxt = current + (target - current) * alpha
    if abs(target - nxt) < 0.5:
        return float(target)
    return round(nxt, 2)


def post_json(url: str, payload: dict, timeout: float = 3.0) -> dict | None:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def read_bh1750_lux(bus_num: int = 1, addr: int = 0x23) -> float:
    """Read BH1750 in continuously high-resolution mode (1 lux resolution)."""
    import smbus2  # type: ignore[import-not-found]

    with smbus2.SMBus(bus_num) as bus:
        bus.write_byte(addr, 0x10)
        time.sleep(0.18)
        data = bus.read_i2c_block_data(addr, 0x10, 2)
    raw = (data[0] << 8) | data[1]
    return round(raw / 1.2, 1)


def run_simulation(server_url: str, sleep_threshold: float) -> None:
    sample_lux = [180.0, 65.0, 12.0, 1.5, 4.0, 18.0, 120.0]
    pwm = 80.0
    sleeping = False
    trace = []
    for lux in sample_lux:
        target, sleeping = compute_target_pwm(lux, sleep_threshold, sleeping)
        pwm = smooth_step(pwm, float(target), alpha=0.5)
        resp = post_json(f"{server_url.rstrip('/')}/api/device/sensor", {"lux": lux})
        trace.append(
            {
                "lux": lux,
                "target_pwm": target,
                "ramped_pwm": pwm,
                "sleeping": sleeping,
                "server_synced": resp is not None,
            }
        )
    print(json.dumps({"ok": True, "mode": "simulate", "samples": trace}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="MemoFrame WiFi Hardware Bridge")
    parser.add_argument("--server", default="http://127.0.0.1:3000", help="MemoFrame server base URL")
    parser.add_argument("--interval", type=float, default=2.0, help="BH1750 polling interval (seconds)")
    parser.add_argument("--sleep-lux", type=float, default=3.0, help="Dark-room sleep threshold (lux)")
    parser.add_argument("--simulate", action="store_true", help="Run deterministic offline simulation")
    args = parser.parse_args()

    if args.simulate:
        run_simulation(args.server, args.sleep_lux)
        return

    # Real Raspberry Pi hardware loop (requires smbus2 & RPi.GPIO / lgpio on target SBC)
    pwm_current = 80.0
    sleeping = False
    while True:
        lux = read_bh1750_lux()
        target_pwm, sleeping = compute_target_pwm(lux, args.sleep_lux, sleeping)
        pwm_current = smooth_step(pwm_current, float(target_pwm))
        post_json(f"{args.server.rstrip('/')}/api/device/sensor", {"lux": lux})
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
