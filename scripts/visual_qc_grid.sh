#!/usr/bin/env bash
# One-command 100/100 Technical & Visual QC Script
# Usage: bash scripts/visual_qc_grid.sh /path/to/final.mp4 [/tmp/qc_out]

set -euo pipefail

VIDEO="${1:?Usage: $0 <video.mp4> [out_dir]}"
OUT_DIR="${2:-/tmp/video_qc}"
mkdir -p "$OUT_DIR"

echo "=== 1. Stream & Duration Specs (ffprobe) ==="
ffprobe -v error \
  -show_entries format=duration,size,bit_rate \
  -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,channels,sample_rate \
  -of default=noprint_wrappers=1 "$VIDEO"

DUR=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$VIDEO")
OUTRO_TS=$(python3 -c "print(max(0.0, float('$DUR') - 1.8))")

echo ""
echo "=== 2. Broadcast Loudness Check (volumedetect) ==="
ffmpeg -y -i "$VIDEO" -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"

echo ""
echo "=== 3. Extracting 12-Frame Visual QC Grid (3x4) ==="
ffmpeg -y -i "$VIDEO" -vf "fps=12/${DUR},scale=640:-1,tile=3x4" -frames:v 1 -q:v 2 "$OUT_DIR/qc_grid_3x4.jpg" -v error

echo "=== 4. Extracting Outro Verification Frame (t=${OUTRO_TS}s) ==="
ffmpeg -y -ss "$OUTRO_TS" -i "$VIDEO" -frames:v 1 "$OUT_DIR/qc_outro.png" -v error

ls -lh "$OUT_DIR/qc_grid_3x4.jpg" "$OUT_DIR/qc_outro.png"
echo "QC artifacts ready! Inspect both images visually before publishing."
