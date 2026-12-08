"""Colorie un MNT (altitude par rapport aux PBMA) en tranches façon carte marine, avec un haut d'estran local :
la pleine mer de vives-eaux varie de ~5 m (Bretagne Sud) à ~12 m (Saint-Malo).
Usage : couleur_fonds.py entree.tif sortie_rgba.tif"""
import sys
import numpy as np
from osgeo import gdal
from scipy.interpolate import griddata

gdal.UseExceptions()
src, dst = sys.argv[1], sys.argv[2]
# Pleine mer de vives-eaux (m au-dessus du zéro des cartes), valeurs approchées par port
PMVE = [(48.64, -2.03, 12.2), (48.65, -2.82, 11.1), (48.79, -3.05, 10.5), (48.82, -3.45, 9.4), (48.72, -3.97, 8.8),
        (48.60, -4.56, 7.6), (48.38, -4.50, 7.4), (48.36, -4.78, 6.8), (48.10, -4.33, 7.0), (48.02, -4.54, 5.6),
        (47.87, -3.91, 5.1), (47.73, -3.36, 5.3), (47.54, -2.91, 5.2), (47.64, -2.76, 4.2), (47.30, -2.52, 5.4),
        (49.20, -2.10, 11.5), (49.00, -4.50, 7.5), (47.00, -3.00, 5.0)]
ds = gdal.Open(src); b = ds.GetRasterBand(1); gt = ds.GetGeoTransform()
z = b.ReadAsArray().astype("float32"); nd = b.GetNoDataValue()
vide = ~np.isfinite(z) | (np.abs(z) > 1e5)
if nd is not None: vide |= np.isclose(z, nd)
med = np.median(z[~vide]) if (~vide).any() else -1
if med > 0: z = -z                     # profondeurs comptées vers le bas -> altitude
H, W = z.shape
# champ de PMVE sur une grille grossière puis agrandi
gy, gx = np.mgrid[0:H:64, 0:W:64]
lat = gt[3] + gy * gt[5]; lon = gt[0] + gx * gt[1]
pts = np.array([(p[0], p[1]) for p in PMVE]); val = np.array([p[2] for p in PMVE])
d = np.sqrt((lat[..., None] - pts[:, 0]) ** 2 + ((lon[..., None] - pts[:, 1]) * .68) ** 2) + 1e-3
w = 1 / d ** 3
champ = (w * val).sum(-1) / w.sum(-1)
from scipy.ndimage import zoom
haut = zoom(champ, (H / champ.shape[0], W / champ.shape[1]), order=1)[:H, :W]
if haut.shape != z.shape: haut = np.pad(haut, ((0, H - haut.shape[0]), (0, W - haut.shape[1])), mode="edge")
couleurs = [  # (condition, RGB)
    (z < -10, (255, 255, 255)), ((z >= -10) & (z < -5), (220, 234, 246)), ((z >= -5) & (z < -2), (183, 211, 236)),
    ((z >= -2) & (z < 0), (140, 182, 222)), ((z >= 0) & (z < haut), (186, 214, 168)), (z >= haut, (244, 228, 166))]
rgba = np.zeros((4, H, W), dtype=np.uint8)
for cond, (r, g, bl) in couleurs:
    rgba[0][cond] = r; rgba[1][cond] = g; rgba[2][cond] = bl; rgba[3][cond] = 255
rgba[3][vide] = 0
o = gdal.GetDriverByName("GTiff").Create(dst, W, H, 4, gdal.GDT_Byte, ["TILED=YES", "COMPRESS=DEFLATE", "BIGTIFF=YES"])
o.SetGeoTransform(gt); o.SetProjection(ds.GetProjection() or 'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]]')
for i in range(4): o.GetRasterBand(i + 1).WriteArray(rgba[i])
o.GetRasterBand(4).SetColorInterpretation(gdal.GCI_AlphaBand); o = None
print("colorié", src, "médiane", float(med))
