#!/usr/bin/env bash
# Encode a recorded Isaac Sim run at simulation time with an opening overview.
set -euo pipefail
src="${1:?Usage: tools/preview.sh results/run-folder}"
test -f "$src/result.json" && test -s "$src/frames/0000.png" || exit 1
ffmpeg -nostdin -hide_banner -loglevel error -n \
  -loop 1 -framerate 60 -t 1.5 -i "$src/desk.png" \
  -framerate 60 -start_number 0 -i "$src/frames/%04d.png" \
  -filter_complex '[0:v]setsar=1[desk];[1:v]setsar=1[motion];[desk][motion]concat=n=2:v=1:a=0,format=yuv420p[v]' \
  -map '[v]' -c:v libx264 -preset medium -crf 16 -movflags +faststart \
  -metadata title="30x30 profile desktop | Ball screw axis | Isaac Sim 4.5" "$src/rail_motion.mp4"
