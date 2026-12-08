"""Grille de « sondes » pour Ar Mor, tirée du MNT Shom du Morbihan (20 m, référence PBMA ≈ basse mer coef. 120).
Chaque case de 8×8 mailles (≈ 120 × 180 m) garde le point le MOINS profond (prudent).
Sortie : data/sondes.bin (Int16, décimètres, altitude par rapport aux PBMA, négatif = sous l'eau ; -32768 = vide)
         data/sondes.json (emprise et dimensions)."""
import json, sys
import numpy as np
from osgeo import gdal

gdal.UseExceptions()
src = sys.argv[1]
ds = gdal.Open(src)
b = ds.GetRasterBand(1)
z = b.ReadAsArray().astype("float64")
nd = b.GetNoDataValue()
if nd is not None:
    z[np.isclose(z, nd) | (np.abs(z) > 1e6)] = np.nan
gt = ds.GetGeoTransform()
# même convention que fonds_couleurs.py : point au large forcément sous l'eau
x, y = int((-3.15 - gt[0]) / gt[1]), int((47.40 - gt[3]) / gt[5])
if z[y, x] > 0:
    z = -z
K = 8
H, W = (z.shape[0] // K) * K, (z.shape[1] // K) * K
blocs = z[:H, :W].reshape(H // K, K, W // K, K)
with np.errstate(all="ignore"):
    haut = np.nanmax(blocs, axis=(1, 3))  # le plus haut fond = le moins profond
dm = np.where(np.isnan(haut), -32768, np.clip(np.round(haut * 10), -32767, 32767)).astype("<i2")
dm.tofile("data/sondes.bin")
json.dump({"ouest": gt[0], "nord": gt[3], "pas_lon": gt[1] * K, "pas_lat": -gt[5] * K,
           "colonnes": int(dm.shape[1]), "lignes": int(dm.shape[0]),
           "unite": "decimetre", "reference": "PBMA (plus basses mers astronomiques)",
           "source": "Shom, 2015. MNT topo-bathymétrique côtier Morbihan 20 m (TANDEM)"},
          open("data/sondes.json", "w"))
print(dm.shape, "cases ;", int((dm != -32768).sum()), "remplies")
