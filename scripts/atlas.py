"""Atlas de courants de marée Shom (Licence Ouverte 2.0) -> fichiers compacts pour Ar Mor.
Chaque fichier NetCDF donne U et V pour les coefficients 45 et 95, de PM-6h à PM+6h d'un port de référence.
On garde les pas horaires, on allège la grille (≈250 m dans les zones fines, ≈500 m-1 km dans les grandes),
on recadre sur la mer et on code les vitesses sur 1 octet (pas de 0,05 m/s)."""
import glob, json, os, re, subprocess, urllib.request
import numpy as np, netCDF4

PACKS = ["GOLFE_NORMAND_BRETON", "BRETAGNE_NORD", "FINISTERE", "GASCOGNE"]
PORTS = {"concarneau": "concarneau", "roscoff": "roscoff", "brest": "brest", "saint-malo": "saint-malo", "saint malo": "saint-malo",
         "port-tudy": "port-tudy", "lorient": "lorient", "le conquet": "le-conquet", "saint-quay": "saint-quay"}
ECHELLE = 0.05
os.makedirs("data/atlas", exist_ok=True)
index = []
for pack in PACKS:
    url = f"https://services.data.shom.fr/INSPIRE/telechargement/prepackageGroup/ATLASCOURANTS2D_NETCDF_{pack}_PACK_DL/prepackage/ATLASCOURANTS2D_NETCDF_{pack}/file/ATLASCOURANTS2D_NETCDF_{pack}.7z"
    d = f"/tmp/atlas/{pack}"; os.makedirs(d, exist_ok=True)
    print("téléchargement", pack, flush=True)
    urllib.request.urlretrieve(url, f"{d}/a.7z")
    subprocess.run(["7z", "x", "-y", f"-o{d}", f"{d}/a.7z"], check=True, stdout=subprocess.DEVNULL)
    os.remove(f"{d}/a.7z")
    for f in sorted(glob.glob(f"{d}/**/*.nc", recursive=True)):
        nom = os.path.basename(f)
        m = re.search(r"-(\d+)(M|KM)-", nom.upper())
        res = int(m.group(1)) * (1000 if m.group(2) == "KM" else 1) if m else 500
        ds = netCDF4.Dataset(f)
        com = ds.variables["time"].getncattr("comment") if "comment" in ds.variables["time"].ncattrs() else ""
        ref = com.split(":")[-1].strip().split()  # ex. ['PM', 'Concarneau']
        typ, port = (ref[0], " ".join(ref[1:]).lower()) if ref else ("PM", "brest")
        port_id = PORTS.get(port.replace("-", " ").replace("_", " "), PORTS.get(port, None))
        lat = ds.variables["latitude"][:].astype(float); lon = ds.variables["longitude"][:].astype(float)
        span = lat.max() - lat.min()
        if res < 100:
            print("  ignoré (trop fin)", nom, res, "m"); continue
        cible = 500 if span > 0.6 else 250
        k = max(1, round(cible / res))
        tps = ds.variables["time"][:].astype(int); pas = np.where(tps % 60 == 0)[0]
        U = np.ma.filled(ds.variables["U"][:, pas, 0, ::k, ::k].astype(float), np.nan)
        V = np.ma.filled(ds.variables["V"][:, pas, 0, ::k, ::k].astype(float), np.nan)
        U[np.abs(U) > 50] = np.nan; V[np.abs(V) > 50] = np.nan
        la, lo = lat[::k], lon[::k]
        if pack == "GASCOGNE":                                         # on ne garde que la Bretagne Sud
            hors = (la[:, None] < 46.8) | (lo[None, :] < -6.0) | (lo[None, :] > -1.9)
            U[..., hors] = np.nan; V[..., hors] = np.nan
        ok = ~np.isnan(U).all(axis=(0, 1))
        ys, xs = np.where(ok)
        if not len(ys): print("  vide", nom); continue
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        U, V, la, lo = U[:, :, y0:y1, x0:x1], V[:, :, y0:y1, x0:x1], la[y0:y1], lo[x0:x1]
        if la[0] > la[-1]: U, V, la = U[:, :, ::-1], V[:, :, ::-1], la[::-1]
        q = np.stack([U, V], axis=2) / ECHELLE                       # [coef][heure][composante][y][x]
        q = np.where(np.isnan(q), -128, np.clip(np.round(q), -127, 127)).astype(np.int8)
        sortie = nom.replace(".nc", ".bin").replace("ATLASDYN-SURF_TELEMAC2D_", "")
        q.tofile(f"data/atlas/{sortie}")
        index.append({"fichier": sortie, "res": res * k, "ref": port_id, "type": typ, "coef": [int(c) for c in ds.variables["coeff"][:]],
                      "heures": len(pas), "ny": len(la), "nx": len(lo), "lat0": round(float(la[0]), 6), "dlat": round(float(la[1] - la[0]), 7),
                      "lon0": round(float(lo[0]), 6), "dlon": round(float(lo[1] - lo[0]), 7), "echelle": ECHELLE})
        print(f"  {nom} : réf {typ} {port} -> {port_id}, {res} m -> {res*k} m, {len(la)}x{len(lo)}, {os.path.getsize('data/atlas/' + sortie)//1024} Ko", flush=True)
    subprocess.run(["rm", "-rf", d])
index.sort(key=lambda z: z["res"])        # les plus fins d'abord
json.dump({"source": "Shom – Atlas de courants de marée 2D (Licence Ouverte 2.0)", "zones": index}, open("data/atlas/index.json", "w"), indent=0)
print("total", sum(os.path.getsize(f) for f in glob.glob("data/atlas/*")) // 1024, "Ko")
