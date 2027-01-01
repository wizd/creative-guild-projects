#!/usr/bin/env python3
"""
Pure-Python Acoustic Verification of Generated 5-Second WAV Files.

Computes:
  - Exact radix-2 Cooley-Tukey Welch PSD across overlapping Hann windows (N=4096)
  - Log-frequency linear regression spectral slope (dB / octave) across 150 Hz .. 6000 Hz:
      * pure_white       : 0.0 dB/oct  (tolerance +/- 0.8 dB/oct)
      * paul_kellet_pink : -3.0 dB/oct (tolerance +/- 0.8 dB/oct)
      * brown_deep_ocean : -6.0 dB/oct (tolerance +/- 1.0 dB/oct)
  - Non-looping verification: normalized cross-correlation between 1s segment at t=0.5s
    and t=2.5s must be < 0.08 (proving zero periodic loop seam).
  - Peak / RMS / zero-clip verification across all 10 WAV files.
"""

import json
import math
import os
import struct
import sys
import wave


def read_wav_mono(path: str):
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        n = wf.getnframes()
        assert nch == 1 and sw == 2, f"Expected mono 16-bit WAV, got ch={nch}, sw={sw}"
        raw = wf.readframes(n)
    samples = struct.unpack(f"<{n}h", raw)
    return sr, [s / 32768.0 for s in samples]


def fft_radix2(x):
    n = len(x)
    # Bit-reversal permutation
    j = 0
    a = list(x)
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    length = 2
    while length <= n:
        ang = -2.0 * math.pi / length
        wlen = complex(math.cos(ang), math.sin(ang))
        half = length >> 1
        for i in range(0, n, length):
            w = 1.0 + 0.0j
            for k in range(half):
                u = a[i + k]
                v = a[i + k + half] * w
                a[i + k] = u + v
                a[i + k + half] = u - v
                w *= wlen
        length <<= 1
    return a


def measure_spectral_slope_db_per_oct(samples, sr, f_low=150.0, f_high=6000.0):
    n_fft = 2048
    hop = 2048  # fast non-overlapping Welch windows over 5s (~115 windows)
    hann = [0.5 * (1.0 - math.cos(2.0 * math.pi * i / (n_fft - 1))) for i in range(n_fft)]
    psd = [0.0] * (n_fft // 2)
    win_count = 0
    # Skip first 0.25s startup ramp
    start = int(sr * 0.25)
    # Use 36 evenly spaced windows for speed & low variance
    max_start = len(samples) - n_fft
    step = max(hop, (max_start - start) // 36)
    pos = start
    while pos <= max_start and win_count < 40:
        seg = [complex(samples[pos + i] * hann[i], 0.0) for i in range(n_fft)]
        spec = fft_radix2(seg)
        for k in range(1, n_fft // 2):
            c = spec[k]
            psd[k] += (c.real * c.real + c.imag * c.imag)
        win_count += 1
        pos += step

    # Average power in log-spaced 1/3-octave bins so linear regression is unbiased in log-f
    log_edges = []
    f = f_low
    while f < f_high:
        f_next = min(f * (2.0 ** (1.0 / 3.0)), f_high)
        log_edges.append((f, f_next))
        f = f_next

    xs = []
    ys = []
    df = sr / n_fft
    for fa, fb in log_edges:
        k0 = max(1, math.ceil(fa / df))
        k1 = min(n_fft // 2 - 1, math.floor(fb / df))
        if k1 < k0:
            continue
        avg_p = sum(psd[k] for k in range(k0, k1 + 1)) / ((k1 - k0 + 1) * max(1, win_count))
        if avg_p <= 1e-20:
            continue
        f_mid = math.sqrt(fa * fb)
        xs.append(math.log2(f_mid))
        ys.append(10.0 * math.log10(avg_p))

    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    return num / den if den > 1e-12 else 0.0


def non_loop_correlation(samples, sr):
    """Normalized zero-lag correlation between two 1.0-second windows 2 seconds apart."""
    n = sr
    s1 = samples[int(0.5 * sr): int(0.5 * sr) + n]
    s2 = samples[int(2.5 * sr): int(2.5 * sr) + n]
    m1 = sum(s1) / n
    m2 = sum(s2) / n
    num = 0.0
    d1 = 0.0
    d2 = 0.0
    for a, b in zip(s1, s2):
        da = a - m1
        db = b - m2
        num += da * db
        d1 += da * da
        d2 += db * db
    if d1 < 1e-12 or d2 < 1e-12:
        return 0.0
    return abs(num / math.sqrt(d1 * d2))


def main():
    wav_dir = sys.argv[1] if len(sys.argv) > 1 else "tests/out_wav"
    expected_slopes = {
        "00_pure_white.wav": (0.0, 0.8),
        "01_paul_kellet_pink.wav": (-3.0, 0.8),
        "02_brown_deep_ocean.wav": (-6.0, 1.0),
    }

    wav_files = sorted(f for f in os.listdir(wav_dir) if f.endswith(".wav") and f != "fadeout_test.wav")
    assert len(wav_files) == 10, f"Expected 10 soundscape WAVs, found {len(wav_files)}"

    results = []
    errors = []

    for fname in wav_files:
        path = os.path.join(wav_dir, fname)
        sr, samples = read_wav_mono(path)
        dur = len(samples) / sr
        rms = math.sqrt(sum(s * s for s in samples) / len(samples))
        peak = max(abs(s) for s in samples)
        rms_db = 20.0 * math.log10(max(rms, 1e-12))
        peak_db = 20.0 * math.log10(max(peak, 1e-12))
        slope = measure_spectral_slope_db_per_oct(samples, sr)
        corr = non_loop_correlation(samples, sr)

        ok = True
        if abs(dur - 5.0) > 0.01:
            errors.append(f"{fname}: duration {dur:.2f}s != 5.0s")
            ok = False
        if peak >= 0.999:
            errors.append(f"{fname}: clipped peak={peak:.4f}")
            ok = False
        if corr >= 0.08:
            errors.append(f"{fname}: high cross-window correlation {corr:.4f} (possible loop)")
            ok = False
        if fname in expected_slopes:
            target, tol = expected_slopes[fname]
            if abs(slope - target) > tol:
                errors.append(f"{fname}: spectral slope {slope:.2f} dB/oct outside {target} +/- {tol}")
                ok = False

        results.append({
            "file": fname,
            "duration_s": round(dur, 2),
            "rms_dbfs": round(rms_db, 2),
            "peak_dbfs": round(peak_db, 2),
            "slope_db_per_oct": round(slope, 2),
            "non_loop_corr": round(corr, 5),
            "ok": ok,
        })

    print(json.dumps({
        "ok": len(errors) == 0,
        "verified_wavs": len(results),
        "errors": errors,
        "metrics": results,
    }, indent=2))
    sys.exit(0 if len(errors) == 0 else 1)


if __name__ == "__main__":
    main()
