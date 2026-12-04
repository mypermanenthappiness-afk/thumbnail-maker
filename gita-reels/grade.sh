#!/bin/bash
# Bright, warm, glowing "cinematic" grade for Gita-reel stills (mp, 2026-12-04: "little bright and cinematic, glowy").
# Usage: ./grade.sh <episode-folder>   -> keeps originals in assets/scenes-original/, writes graded copies to assets/scenes/
set -e
E="$1"; O="$E/assets/scenes-original"; S="$E/assets/scenes"
mkdir -p "$O"; [ -z "$(ls -A "$O")" ] && cp "$S"/*.jpg "$O"/
G="eq=gamma=1.32:brightness=0.04:saturation=1.38:contrast=1.06,colorbalance=rs=0.06:gs=0.01:bs=-0.06:rm=0.10:gm=0.04:bm=-0.08:rh=0.08:gh=0.05:bh=-0.06,curves=all='0/0 0.12/0.08 1/1',split[a][b];[b]curves=all='0/0 0.45/0.08 1/1',gblur=sigma=35[g];[a][g]blend=all_mode=screen:all_opacity=0.7,unsharp=5:5:0.6"
for f in "$O"/*.jpg; do ffmpeg -v error -y -i "$f" -filter_complex "$G" -q:v 2 "$S/$(basename "$f")"; done
echo "graded $(ls "$O" | wc -l) stills"
