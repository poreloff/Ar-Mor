#!/usr/bin/env bash
# Fabrique les tuiles "fonds marins" façon carte marine à partir du MNT Shom du Morbihan
# (20 m, référence : plus basses mers astronomiques ≈ basse mer de coefficient 120).
# Lancé une fois par GitHub Actions (.github/workflows/fonds.yml). Résultat : tiles/fonds/{z}/{x}/{y}.png
set -euo pipefail
URL="https://services.data.shom.fr/INSPIRE/telechargement/prepackageGroup/MNT_COTIER_MORBIHAN_TANDEM_20m_PBMA_4326_PACK_DL/prepackage/MNT_COTIER_MORBIHAN_TANDEM_PBMA/file/MNT_COTIER_MORBIHAN_TANDEM_PBMA.7z"
T=$(mktemp -d)
curl -fsSL -A "meteo-nav-perso/1.0 (github.com/poreloff/Morvar-ch)" -o "$T/mnt.7z" "$URL"
7z x -y -o"$T/mnt" "$T/mnt.7z" > /dev/null
find "$T/mnt" -type f | head -50
# Premier fichier raster lisible par GDAL (on privilégie tif / asc / grd / bag)
RASTER=""
for f in $(find "$T/mnt" -type f \( -iname '*.tif' -o -iname '*.asc' -o -iname '*.grd' -o -iname '*.bag' -o -iname '*.nc' -o -iname 'hdr.adf' -o -iname '*.glz' \) | sort); do
  if gdalinfo "$f" > /dev/null 2>&1; then RASTER="$f"; break; fi
done
[ -n "$RASTER" ] || { echo "Aucun raster lisible"; exit 1; }
echo "Raster : $RASTER"; gdalinfo "$RASTER" | head -30
# Lissage : la grille de 20 m est rééchantillonnée à 5 m par interpolation (spline cubique)
# pour que les limites entre tranches de profondeur soient des courbes et non des escaliers.
gdalwarp -q -overwrite -s_srs EPSG:4326 -t_srs EPSG:4326 -tr 0.00005 0.00005 -r cubicspline \
  -srcnodata 1.70141e+38 -dstnodata -99999 -co TILED=YES -co COMPRESS=DEFLATE "$RASTER" "$T/lisse.tif"
python3 scripts/fonds_couleurs.py "$T/lisse.tif" "$T/couleurs.txt"
gdaldem color-relief -alpha -co TILED=YES -co COMPRESS=DEFLATE "$T/lisse.tif" "$T/couleurs.txt" "$T/couleur.tif"
rm -rf tiles/fonds
gdal2tiles.py --xyz --s_srs EPSG:4326 -z 8-15 -w none -r near --processes=4 "$T/couleur.tif" tiles/fonds > /dev/null
du -sh tiles/fonds; find tiles/fonds -name '*.png' | wc -l
