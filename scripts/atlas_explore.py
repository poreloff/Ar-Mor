"""Exploration des atlas de courants Shom (structure des fichiers NetCDF)."""
import glob, os, subprocess, sys, urllib.request
import netCDF4
ZONES = ["GASCOGNE", "BRETAGNE_NORD", "GOLFE_NORMAND_BRETON"]
for z in ZONES:
    url = f"https://services.data.shom.fr/INSPIRE/telechargement/prepackageGroup/ATLASCOURANTS2D_NETCDF_{z}_PACK_DL/prepackage/ATLASCOURANTS2D_NETCDF_{z}/file/ATLASCOURANTS2D_NETCDF_{z}.7z"
    d = f"/tmp/atlas/{z}"; os.makedirs(d, exist_ok=True)
    urllib.request.urlretrieve(url, f"{d}/a.7z")
    subprocess.run(["7z", "x", "-y", f"-o{d}", f"{d}/a.7z"], check=True, stdout=subprocess.DEVNULL)
    for f in sorted(glob.glob(f"{d}/**/*", recursive=True)):
        if os.path.isfile(f): print(z, os.path.relpath(f, d), os.path.getsize(f) // 1024, "Ko")
    for f in sorted(glob.glob(f"{d}/**/*.nc", recursive=True))[:2]:
        ds = netCDF4.Dataset(f)
        print("==", os.path.basename(f)); print(" attrs:", {k: str(ds.getncattr(k))[:150] for k in ds.ncattrs()})
        for n, v in ds.variables.items():
            print("  var", n, v.dimensions, v.shape, {k: str(v.getncattr(k))[:80] for k in v.ncattrs()})
            if v.ndim == 1 and v.size < 40: print("    =", v[:].tolist())
    for f in sorted(glob.glob(f"{d}/**/*.txt", recursive=True) + glob.glob(f"{d}/**/*.xml", recursive=True))[:2]:
        print("== texte", f); print(open(f, errors="replace").read()[:1500])
