#!/bin/sh
# Web copies of the photoreal renders: the sauna gallery and the 360° photos. Needs cwebp (brew install webp).
# Run from the repository root after photoreal.py: sh blender/web_photoreal.sh [gallery|panoramas|poster]
set -e
R=~/dev/longevityclinic-blender-assets/renders/photoreal
W=public/sauna-renders
case "${1:-gallery}" in
gallery)
  for s in overview_dusk finska_day finska_interior_day plunge_day lounge_interior_day pool_day ceremonial_winter_dusk overview_winter_day; do
    n=$(echo "$s" | tr _ -)
    cwebp -quiet -q 80 -m 6 -resize 1920 0 "$R/$s.png" -o "$W/$n.webp"
    cwebp -quiet -q 70 -resize 320 0 "$R/$s.png" -o "$W/$n-thumb.webp"
  done ;;
panoramas) # full size and a smaller one for phones
  for f in areal finska herbal solna odpocivarna ochlazeni bazen u-vody klinika vstup potok; do
    cwebp -quiet -q 78 -m 6 -resize 6144 3072 "$R/panoramas/$f.png" -o "$W/pano-$f.webp"
    cwebp -quiet -q 78 -m 6 -resize 4096 2048 "$R/panoramas/$f.png" -o "$W/pano-$f-m.webp"
  done ;;
poster) # still shown before the film starts
  cwebp -quiet -q 80 -m 6 -resize 1600 0 "$R/tour_frames/0001.png" -o "$W/video-poster.webp" ;;
esac
