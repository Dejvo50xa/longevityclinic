# Blender verze lesních lázní

Fotorealistická verze 3D areálu z `src/Sauna.jsx`: stejné rozmístění, skutečné textury
a skenovaná vegetace z Poly Haven (CC0), osvětlení z fotografií oblohy.

```bash
python3 blender/fetch_assets.py                     # ~3,3 GB (Poly Haven + ambientCG, CC0) do ~/dev/longevityclinic-blender-assets
blender -b -P blender/build_scene.py                # postaví scénu -> sauna_photoreal.blend
B=~/dev/longevityclinic-blender-assets/sauna_photoreal.blend
blender -b $B -P blender/photoreal.py                 # 8 fotek galerie, 2880 × 1620 (~1 h)
blender -b $B -P blender/photoreal.py -- --panoramas  # 11 × 360° fotek; hotové přeskočí
blender -b $B -P blender/photoreal.py -- --video      # průlet 44 s, den + soumrak; dá se přerušit a pustit znovu
blender -b $B -P blender/photoreal.py -- --video --encode   # snímky -> public/sauna-renders/flythrough.mp4
sh blender/web_photoreal.sh gallery                   # kopie pro web; dále: panoramas, poster
```

- `scene_kit.py` — stavebnice geometrie, materiály, sníh, rozmisťování vegetace, nastavení renderu
- `scene_parts.py` — rozmístění objektů přeložené z webové scény, krajina, les, světla, kamery (`SHOTS`)
- `people.py` — realistické postavy (MakeHuman) místo bílých figurín, stejná místa a pózy
- `photoreal.py` — fotorealistické světlo: obloha, slunce, expozice a clona pro každý snímek zvlášť
- `erosion.py` — eroze hory a terénu (rýhy a koryta po vodě)
- `render.py` — nálady den / soumrak / zima (`MODES`), seznam snímků (`STILLS`), trasa videa (`TOUR`)

360° fotky pro web (`cwebp` z Homebrew): plná verze 6144 px a menší `-m` pro telefony.

```bash
sh blender/web_photoreal.sh panoramas
```

Náhled: `photoreal.py -- --only finska_day --quick`, `photoreal.py -- --panoramas --only finska --quick`. Výstupy jdou do `~/dev/longevityclinic-blender-assets/renders/photoreal/`
a do gitu nepatří. První render na GPU trvá déle (kompilace kernelů).

## Lidé (volitelné)

Realistické postavy vyrábí rozšíření MakeHuman for Blender (MPFB, zdarma). Bez něj zůstanou bílé figuríny.

1. Blender → Edit → Preferences → Get Extensions → nainstalovat „MPFB“.
2. Z <https://static.makehumancommunity.org/assets/assetpacks.html> stáhnout a rozbalit do datové složky MPFB
   (`~/Library/Application Support/Blender/5.2/extensions/.user/user_default/mpfb/data`):
   `makehuman_system_assets` a `skins01`, `skins02` (CC0) a pro plavky `underwear03` a `pants03` (CC-BY).

Zdroje s licencí CC-BY (uvádět autora při zveřejnění): balíčky MakeHuman „Underwear 03“ a „Pants 03“,
autoři uvedeni v souborech balíčků, makehumancommunity.org.
