"""Grille de « sondes » tirée d'un MNT Shom (référence PBMA ≈ basse mer de coefficient 120).
Chaque case garde le point le MOINS profond (prudent) : blocs de 4×4 mailles pour les MNT à 20 m, maille d'origine sinon.
Usage : sondes.py mnt.tif nom  -> data/sondes-<nom>.bin (Int16, décimètres, altitude / PBMA, négatif = sous l'eau ; -32768 = vide)
et ajoute l'emprise à data/sondes.json (liste, du plus fin au plus grossier)."""
import json, sys
import numpy as np
from osgeo import gdal

gdal.UseExceptions()
src, nom = sys.argv[1], sys.argv[2]
ds = gdal.Open(src); b = ds.GetRasterBand(1)
z = b.ReadAsArray().astype("float64"); nd = b.GetNoDataValue()
z[~np.isfinite(z) | (np.abs(z) > 1e5)] = np.nan
if nd is not None: z[np.isclose(z, nd)] = np.nan
if np.nanmedian(z) > 0: z = -z              # profondeurs positives -> altitude
gt = ds.GetGeoTransform()
K = 5 if abs(gt[1]) < 0.0005 else 3
H, W = (z.shape[0] // K) * K, (z.shape[1] // K) * K
with np.errstate(all="ignore"):
    haut = np.nanmax(z[:H, :W].reshape(H // K, K, W // K, K), axis=(1, 3))
dm = np.where(np.isnan(haut), -32768, np.clip(np.round(haut * 10), -32767, 32767)).astype("<i2")
dm.tofile(f"data/sondes-{nom}.bin")
liste = json.load(open("data/sondes.json"))
liste.append({"nom": nom, "fichier": f"sondes-{nom}.bin", "ouest": gt[0], "nord": gt[3], "pas_lon": gt[1] * K, "pas_lat": -gt[5] * K,
              "colonnes": int(dm.shape[1]), "lignes": int(dm.shape[0]), "unite": "decimetre", "reference": "PBMA"})
liste.sort(key=lambda g: g["pas_lon"])
json.dump(liste, open("data/sondes.json", "w"))
print(nom, dm.shape, "cases ;", int((dm != -32768).sum()), "remplies ;", dm.nbytes // 1024, "Ko")
