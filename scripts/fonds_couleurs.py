"""Table de couleurs par tranches (même charte que les cartes marines / Nav&Co) :
terre jaune, estran vert, puis bleus de moins en moins soutenus jusqu'au blanc pour le profond.
Détecte si le MNT est en altitude (fond négatif) ou en profondeur (fond positif)."""
import sys
from osgeo import gdal

src, sortie = sys.argv[1], sys.argv[2]
ds = gdal.Open(src)
b = ds.GetRasterBand(1)
gt = ds.GetGeoTransform()


def val(lat, lon):
    x, y = int((lon - gt[0]) / gt[1]), int((lat - gt[3]) / gt[5])
    return float(b.ReadAsArray(x, y, 1, 1)[0][0])


# Point au large entre Quiberon et Belle-Île : forcément en eau profonde
fond = val(47.40, -3.15)
signe = -1 if fond > 0 else 1   # fond positif => profondeurs comptées vers le bas
print("valeur au large :", fond, "=> signe", signe)
PMVE = 5.3  # haut de l'estran ≈ pleine mer de vives-eaux au-dessus des PBMA (golfe du Morbihan, approché)
tranches = [  # (altitude basse, altitude haute, couleur RGB) — altitude par rapport aux PBMA, vers le haut
    (-10000, -10, (255, 255, 255)),   # plus de 10 m : blanc
    (-10, -5, (220, 234, 246)),       # 5 à 10 m
    (-5, -2, (183, 211, 236)),        # 2 à 5 m
    (-2, 0, (140, 182, 222)),         # 0 à 2 m : bleu soutenu
    (0, PMVE, (186, 214, 168)),       # estran : vert
    (PMVE, 10000, (244, 228, 166)),   # terre : jaune
]
nd = b.GetNoDataValue()
with open(sortie, "w") as f:
    if nd is not None:
        f.write(f"{nd} 0 0 0 0\n")
    f.write("nv 0 0 0 0\n")
    lignes = []
    for bas, haut, (r, g, bl) in tranches:
        for z in (bas + 0.001, haut):
            lignes.append((z * signe, f"{r} {g} {bl} 255"))
    for z, c in sorted(lignes):
        f.write(f"{z:.3f} {c}\n")
print(open(sortie).read())
