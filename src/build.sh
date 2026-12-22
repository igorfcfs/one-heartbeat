#!/bin/sh
# simulate both valves and build every mesh (about 5 minutes on 2 CPU cores)
set -e; cd "$(dirname "$0")"
CC="gcc -O3 -march=native -ffast-math"
$CC mitral_sim.c -o mitral_sim -lm; $CC aortic_sim.c -o aortic_sim -lm; $CC -shared -fPIC rend.c -o rend.so -lm
./mitral_sim 240 16            # writes sim.bin, chord.txt
./aortic_sim 240 24            # writes ao.bin
python3 collagen.py; python3 lvbuild.py; python3 hbuild.py
