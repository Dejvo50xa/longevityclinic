#!/bin/sh
# Web copies for the live 3D map: plant sheets from bake_impostors.py and five surface textures.
# Needs cwebp and magick (brew install webp imagemagick). Run from the repository root.
set -e
A=~/dev/longevityclinic-blender-assets
W=public/sauna-map
mkdir -p $W
for p in fir_a:2040 fir_b:2040 sapling:1536 leafy:3072 leafy_bare:2048 shrub:1020; do
  n=${p%%:*} s=${p##*:}
  # -exact keeps the colour hidden under transparent pixels, otherwise leaves get dark outlines
  cwebp -quiet -exact -q 72 -alpha_q 60 -m 6 -resize $s $s "$A/impostors/${n}_color.png" -o "$W/$n.webp"
  cwebp -quiet -exact -q 72 -alpha_q 50 -m 6 -resize $((s / 2)) $((s / 2)) "$A/impostors/${n}_color.png" -o "$W/$n-m.webp"
  cwebp -quiet -noalpha -q 70 -m 6 -resize $((s / 2)) $((s / 2)) "$A/impostors/${n}_normal.png" -o "$W/$n-n.webp"
  cwebp -quiet -noalpha -q 65 -m 6 -resize $((s / 4)) $((s / 4)) "$A/impostors/${n}_normal.png" -o "$W/$n-n-m.webp"
done
for t in wood:Wood049 grass:Grass004 forest:forrest_ground_01 gravel:gravel_floor_03 rock:rock_face_03; do
  cwebp -quiet -q 72 -m 6 -resize 1024 1024 "$A/textures/${t##*:}/diffuse.jpg" -o "$W/tex-${t%%:*}.webp"
done
