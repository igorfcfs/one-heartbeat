#!/bin/sh
# Inter and Cormorant Garamond (both SIL OFL), fetched from npm and converted to TTF
set -e; cd "$(dirname "$0")"; mkdir -p f; cd f
npm pack @fontsource/inter @fontsource/cormorant-garamond >/dev/null 2>&1; for z in *.tgz; do mkdir -p "x_$z"; tar xzf "$z" -C "x_$z"; done
python3 - <<'P'
import glob; from fontTools.ttLib import TTFont
for p,o in (('inter-latin-300-normal','i3'),('inter-latin-500-normal','i5'),('cormorant-garamond-latin-500-italic','g5i'),('cormorant-garamond-latin-500-normal','g5')):
    f=TTFont(glob.glob('x_*/**/'+p+'.woff',recursive=True)[0]); f.flavor=None; f.save(o+'.ttf')
P
rm -rf x_* *.tgz
