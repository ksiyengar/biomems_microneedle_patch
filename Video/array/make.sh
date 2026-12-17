#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR="$PWD"
FF=ffmpeg
python -B read_centers.py
clang++ -std=c++17 -O3 -ffast-math -mcpu=native render.cpp -o render
for f in 0 60 120 180;do ./render "$f" | "$FF" -hide_banner -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -i - -frames:v 1 -vf "crop=1164:904:728:90" "preview$f.png";done
if [ "${1:-}" = preview ];then exit 0;fi
./render | "$FF" -loglevel error -y -f rawvideo -s 1920x1080 -pix_fmt rgb24 -r 30 -i - -an -c:v libx264 -preset fast -crf 14 -vf scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart array.mp4
