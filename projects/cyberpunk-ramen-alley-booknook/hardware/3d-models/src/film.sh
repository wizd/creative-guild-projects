#!/bin/sh
# Run from the kit root. Regenerates the numbered frames and presentation movie.
set -eu
mkdir -p ../work/frames
python3 -I src/rain.py
for first in 1 25 49 73 97 121; do
    blender -b scene.blend -t 6 --python-exit-code 1 -P src/render.py -- 1 5 $(seq "$first" "$((first+23))")
done
ffmpeg -v error -y -framerate 24 -start_number 1 -i ../work/frames/frame_%04d.png -i ../work/rain.wav -t 6 -c:v libx264 -crf 15 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart final.mp4
ffmpeg -v error -xerror -i final.mp4 -f null -
ffmpeg -v error -y -i final.mp4 -vf 'fps=2,scale=320:360,tile=4x3' -frames:v 1 -q:v 2 contact.jpg
