#!/bin/bash
# sheet.sh out.jpg scene:time ... : take stills in two parallel browsers and tile them 3 across
cd "$(dirname "$0")"; o=$1; shift; h=$((($#+1)/2)); a=("${@:1:h}"); b=("${@:h+1}")
node render.cjs shots "${a[@]}" 2>&1 | tail -8 & [ ${#b[@]} -gt 0 ] && node render.cjs shots "${b[@]}" 2>&1 | tail -8 & wait
i=0; mkdir -p out/tile; find out/tile -name 't*.jpg' -delete; for x in "$@"; do cp "out/shot-${x/:/_}.jpg" $(printf out/tile/t%02d.jpg $i); i=$((i+1)); done
ffmpeg -y -loglevel error -i out/tile/t%02d.jpg -vf "scale=800:-1,tile=3x$((($#+2)/3)):padding=8" -frames:v 1 "out/$o"
