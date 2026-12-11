#!/usr/bin/env python3
"""
Lyria 3.5 / Orchestral Score RMS Energy Analyzer & Surgical Peak Splicer.

Skips slow intros, splices two peak/outro segments with an equal-power
cosine/sine crossfade, and matches the exact documentary video duration.

Example:
  python3 score_energy_splice.py \
    --input /path/to/lyria_score.mp4 \
    --output /tmp/score_edited.wav \
    --seg-a 84.0,124.6 \
    --seg-b 145.0,177.0 \
    --crossfade 3.0
"""

import argparse
import os
import subprocess
import tempfile
import wave
import numpy as np


def parse_range(spec: str):
    start_s, end_s = spec.split(",")
    return float(start_s.strip()), float(end_s.strip())


def main():
    parser = argparse.ArgumentParser(description="Analyze RMS energy and splice orchestral score peaks.")
    parser.add_argument("--input", required=True, help="Source audio/video file (e.g., Lyria 3.5 MP4/WAV)")
    parser.add_argument("--output", required=True, help="Output 48kHz stereo WAV path")
    parser.add_argument("--seg-a", default="84.0,124.6", help="First climax segment start,end in seconds")
    parser.add_argument("--seg-b", default="145.0,177.0", help="Second climax + natural outro start,end in seconds")
    parser.add_argument("--crossfade", type=float, default=3.0, help="Equal-power crossfade duration in seconds")
    parser.add_argument("--fade-in", type=float, default=1.5, help="Opening fade-in duration in seconds")
    parser.add_argument("--fade-out", type=float, default=2.0, help="Closing fade-out duration in seconds")
    parser.add_argument("--analyze-only", action="store_true", help="Only print 10s RMS energy profile")
    args = parser.parse_args()

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        raw_wav = tf.name

    try:
        subprocess.run(
            ["ffmpeg", "-y", "-i", args.input, "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", raw_wav],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with wave.open(raw_wav, "rb") as wf:
            sr = wf.getframerate()
            data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768.0
    finally:
        if os.path.exists(raw_wav):
            os.remove(raw_wav)

    dur = len(data) / sr
    print(f"Loaded score: {dur:.2f}s ({sr}Hz stereo)")
    for s in range(0, int(dur), 10):
        seg = data[s * sr : min(len(data), (s + 10) * sr)]
        rms = float(np.sqrt(np.mean(seg ** 2)))
        bar = "#" * int(rms * 140)
        print(f"  {s:3d}s-{min(int(dur), s + 10):3d}s: {rms:.4f} {bar}")

    if args.analyze_only:
        return

    a0, a1 = parse_range(args.seg_a)
    b0, b1 = parse_range(args.seg_b)
    seg_a = data[int(a0 * sr) : int(a1 * sr)].copy()
    seg_b = data[int(b0 * sr) : int(b1 * sr)].copy()

    xf_n = int(args.crossfade * sr)
    t_xf = np.linspace(0, 1, xf_n, dtype=np.float32)[:, None]
    fade_out = np.cos(t_xf * np.pi / 2.0)
    fade_in = np.sin(t_xf * np.pi / 2.0)

    score = np.vstack([
        seg_a[:-xf_n],
        seg_a[-xf_n:] * fade_out + seg_b[:xf_n] * fade_in,
        seg_b[xf_n:],
    ])

    fi_n = int(args.fade_in * sr)
    fo_n = int(args.fade_out * sr)
    if fi_n > 0:
        score[:fi_n] *= np.linspace(0, 1, fi_n, dtype=np.float32)[:, None]
    if fo_n > 0:
        score[-fo_n:] *= np.linspace(1, 0, fo_n, dtype=np.float32)[:, None]

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    pcm = np.clip(score * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(args.output, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    print(f"Saved spliced score: {args.output} ({len(score) / sr:.2f}s)")


if __name__ == "__main__":
    main()
