#!/bin/sh
# full film, 1290 frames at 1920x1080 (roughly 2 to 8 s per frame per core)
set -e; cd "$(dirname "$0")"; mkdir -p seg
for s in ext cap mit ao cut; do python3 film.py job $s 0 1 seg/$s.mp4; done
python3 audio.py; python3 mix.py
for s in ext cap mit ao cut; do echo "file 'seg/$s.mp4'"; done > list.txt
ffmpeg -v error -y -f concat -safe 0 -i list.txt -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -movflags +faststart one_heartbeat.mp4
