"""Lissage gaussien du MNT (en ignorant les cases vides) pour des limites de profondeur sans escaliers."""
import sys
import numpy as np
from osgeo import gdal
from scipy.ndimage import gaussian_filter

gdal.UseExceptions()
src, dst, sigma = sys.argv[1], sys.argv[2], float(sys.argv[3])
ds = gdal.Open(src); b = ds.GetRasterBand(1)
z = b.ReadAsArray().astype("float32"); nd = b.GetNoDataValue()
vide = ~np.isfinite(z) | (np.abs(z) > 1e6) | (np.isclose(z, nd) if nd is not None else False)
m = (~vide).astype("float32"); z[vide] = 0
num, den = gaussian_filter(z * m, sigma), gaussian_filter(m, sigma)
with np.errstate(all="ignore"):
    out = np.where(den > 0.05, num / den, -99999).astype("float32")      # un peu au-delà du bord, pour un rééchantillonnage propre
# bande 2 : masque de données lissé (0 à 1) ; le seuil à 0,5 après rééchantillonnage donne un trait de côte sans escaliers
d = gdal.GetDriverByName("GTiff").Create(dst, ds.RasterXSize, ds.RasterYSize, 2, gdal.GDT_Float32, ["TILED=YES", "COMPRESS=DEFLATE"])
d.SetGeoTransform(ds.GetGeoTransform()); d.SetProjection(ds.GetProjection() or 'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]]')
ob = d.GetRasterBand(1); ob.SetNoDataValue(-99999); ob.WriteArray(out)
mb = d.GetRasterBand(2); mb.SetNoDataValue(-99999); mb.WriteArray(den.astype("float32")); d = None
print("lissé, sigma =", sigma)
