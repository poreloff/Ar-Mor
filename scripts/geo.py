"""Données géographiques pour Ar Mor -> data/geo.json
- Noms (îles, villes, villages, ports, amers, phares) et mouillages forains / zones d'interdiction : OpenStreetMap / OpenSeaMap (ODbL)
- ZMEL (zones de mouillages et d'équipements légers autorisées par AOT) : DDTM du Morbihan (Licence Ouverte 2.0)"""
import json, os, subprocess, sys, tempfile, time, urllib.parse, urllib.request, zipfile, glob

BB = "47.15,-3.60,47.85,-2.20"          # Lorient – Quiberon – Belle-Île – golfe – Vilaine
UA = {"User-Agent": "ar-mor-perso/1.0 (github.com/poreloff/Ar-Mor)"}
SERVEURS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.private.coffee/api/interpreter"]


def overpass(q):
    for essai in range(4):
        for u in SERVEURS:
            try:
                req = urllib.request.Request(u, data=urllib.parse.urlencode({"data": q}).encode(), headers=UA)
                with urllib.request.urlopen(req, timeout=200) as r:
                    t = r.read().decode()
                if t.startswith("{"):
                    return json.loads(t)["elements"]
                print("réponse inattendue", u, t[:80])
            except Exception as e:
                print("échec", u, e)
        time.sleep(30)
    raise SystemExit("Overpass injoignable")


CATEG = {"spire": "clocher", "tower": "tour", "chimney": "cheminée", "cross": "croix", "dome": "dôme", "mast": "mât",
         "monument": "monument", "obelisk": "obélisque", "windmill": "moulin", "water_tower": "château d'eau", "cairn": "cairn",
         "column": "colonne", "flagstaff": "mât", "radio_mast": "antenne", "tank": "réservoir", "dish_aerial": "antenne"}


def type_lieu(t):
    p, s = t.get("place"), t.get("seamark:type")
    if p in ("island", "islet"): return "ile" if p == "island" else "ilot"
    if p in ("city", "town"): return "ville"
    if p == "village": return "village"
    if p == "hamlet": return "hameau"
    if t.get("leisure") == "marina" or s == "harbour" or t.get("harbour") == "yes": return "port"
    if s == "light_major" or t.get("man_made") == "lighthouse": return "phare"
    if s == "landmark": return "amer"
    return None


def lieux():
    q = f"""[out:json][timeout:180];(
      nwr["place"~"^(island|islet)$"]["name"]({BB});
      node["place"~"^(city|town|village)$"]["name"]({BB});
      nwr["leisure"="marina"]["name"]({BB}); nwr["seamark:type"="harbour"]["name"]({BB});
      nwr["seamark:type"~"^(landmark|light_major)$"]({BB}); nwr["man_made"="lighthouse"]({BB});
    );out center tags;"""
    out, vus = [], set()
    for e in overpass(q):
        t = e.get("tags", {}); typ = type_lieu(t)
        c = e if "lat" in e else e.get("center")
        if not typ or not c: continue
        cat = t.get("seamark:landmark:category", "").split(";")[0]
        nom = t.get("name") or t.get("seamark:name") or CATEG.get(cat, "")
        if not nom: continue
        cle = (nom, typ, round(c["lat"], 2), round(c["lon"], 2))
        if cle in vus: continue
        vus.add(cle)
        out.append({"n": nom, "t": typ, "la": round(c["lat"], 5), "lo": round(c["lon"], 5)})
    print(len(out), "noms :", {k: sum(1 for x in out if x["t"] == k) for k in set(x["t"] for x in out)})
    return out


def zones_osm():
    q = f"""[out:json][timeout:180];(
      nwr["seamark:type"="anchorage"]({BB});
      nwr["seamark:type"="restricted_area"]["seamark:restricted_area:restriction"~"no_anchoring"]({BB});
    );out geom tags;"""
    anc, interdit = [], []
    for e in overpass(q):
        t = e.get("tags", {})
        geo = None
        if e["type"] == "node": geo = [[round(e["lat"], 5), round(e["lon"], 5)]]
        elif e["type"] == "way" and e.get("geometry"): geo = [[round(p["lat"], 5), round(p["lon"], 5)] for p in e["geometry"]]
        elif e["type"] == "relation":
            m = [w for w in e.get("members", []) if w.get("role") == "outer" and w.get("geometry")]
            if m: geo = [[round(p["lat"], 5), round(p["lon"], 5)] for p in m[0]["geometry"]]
        if not geo: continue
        x = {"n": t.get("seamark:name") or t.get("name") or "", "g": geo}
        (anc if t.get("seamark:type") == "anchorage" else interdit).append(x)
    print(len(anc), "mouillages OpenSeaMap,", len(interdit), "zones d'interdiction de mouiller")
    return anc, interdit


def zmel():
    url = "https://atom.geo-ide.developpement-durable.gouv.fr/atomArchive/GetResource?id=501680f5-9211-409c-bfaf-85e5e1ea58d6&dataType=dataset"
    d = tempfile.mkdtemp()
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=200) as r, open(f"{d}/z.zip", "wb") as f:
        f.write(r.read())
    zipfile.ZipFile(f"{d}/z.zip").extractall(d)
    src = (glob.glob(f"{d}/**/*.tab", recursive=True) + glob.glob(f"{d}/**/*.TAB", recursive=True) + glob.glob(f"{d}/**/*.shp", recursive=True))
    print("fichiers ZMEL :", [os.path.basename(s) for s in src])
    zones = []
    for s in src:
        subprocess.run(["ogr2ogr", "-f", "GeoJSON", "-t_srs", "EPSG:4326", "-lco", "COORDINATE_PRECISION=5", f"{d}/z.geojson", s], check=True)
        raw = open(f"{d}/z.geojson", "rb").read()
        try: g = json.loads(raw.decode("utf-8"))
        except UnicodeDecodeError: g = json.loads(raw.decode("cp1252"))   # fichiers MapInfo en Windows-1252
        os.remove(f"{d}/z.geojson")
        if g["features"]: print("champs ZMEL :", g["features"][0]["properties"])
        for ft in g["features"]:
            geom = ft.get("geometry") or {}
            polys = [geom["coordinates"]] if geom.get("type") == "Polygon" else geom.get("coordinates", []) if geom.get("type") == "MultiPolygon" else []
            q = ft.get("properties") or {}
            p = {"commune": (q.get("commune") or "").title(), "lieu": q.get("lieu_dit") or "", "type": q.get("type_zone") or "",
                 "places": q.get("capacite_bateaux_zmel") or "", "fin": q.get("date_echeance") or "", "police": q.get("lien_fichier_arrete_police") or ""}
            for poly in polys:
                zones.append({"p": p, "g": [[y, x] for x, y in poly[0]]})
    print(len(zones), "polygones ZMEL")
    return zones


CATACH = {"1": "Mouillage", "2": "Mouillage en eau profonde", "3": "Mouillage pétroliers", "4": "Mouillage explosifs", "5": "Mouillage de quarantaine",
          "6": "Mouillage hydravions", "7": "Mouillage petites unités", "8": "Mouillage sur bouées", "9": "Mouillage 24 h maximum", "10": "Mouillage temporaire"}
RESTRN = {"1": "mouillage interdit", "2": "mouillage réglementé", "3": "pêche interdite", "4": "pêche réglementée", "5": "chalutage interdit",
          "7": "entrée interdite", "8": "entrée réglementée", "13": "sans sillage", "14": "zone à éviter", "27": "vitesse limitée"}


def shom():
    """Zones de mouillage et zones réglementées de la base Shom « Réglementation – Navigation » (Licence Ouverte 2.0)"""
    la0, lo0, la1, lo1 = BB.split(",")
    def wfs(t):
        u = ("https://services.data.shom.fr/INSPIRE/wfs?service=WFS&version=2.0.0&request=GetFeature&outputFormat=application/json&srsName=EPSG:4326"
             f"&typeNames=REGLEMENTATION_NAVIGATION_BDD_WFS:{t}&bbox={la0},{lo0},{la1},{lo1},urn:ogc:def:crs:EPSG::4326")
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=200) as r:
            return json.loads(r.read().decode())["features"]
    def anneaux(g):   # GeoJSON en EPSG:4326 -> [[lat, lon], ...] (axe lon/lat ou lat/lon selon le serveur)
        if g["type"] == "Point": return [[g["coordinates"]]]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        return [p[0] for p in polys]
    def latlon(c):
        a, b = c[0], c[1]
        return [round(a, 5), round(b, 5)] if a > 40 else [round(b, 5), round(a, 5)]
    out = {"mouillages": [], "regles": []}
    for t in ("achare_polygon", "achare_point"):
        for f in wfs(t):
            p = f["properties"]; cat = (p.get("catach") or "").split(",")[0]
            for ring in anneaux(f["geometry"]):
                out["mouillages"].append({"c": cat, "n": CATACH.get(cat, "Zone de mouillage"), "i": p.get("ninfom") or "", "r": p.get("restrn") or "",
                                          "g": [latlon(c) for c in ring]})
    for f in wfs("resare_polygon"):
        p = f["properties"]; r = [x for x in (p.get("restrn") or "").split(",") if x]
        if not r: continue
        for ring in anneaux(f["geometry"]):
            out["regles"].append({"r": r, "t": ", ".join(RESTRN[x] for x in r if x in RESTRN), "i": p.get("ninfom") or "", "n": p.get("nobjnm") or p.get("objnam") or "",
                                  "g": [latlon(c) for c in ring]})
    print(len(out["mouillages"]), "zones de mouillage Shom ;", len(out["regles"]), "zones réglementées Shom")
    return out


def main():
    out = {"sources": {"noms_mouillages": "© OpenStreetMap / OpenSeaMap (ODbL)", "zmel": "DDTM du Morbihan – ZMEL autorisées (Licence Ouverte 2.0)"}}
    out["lieux"] = lieux()
    out["osm_mouillages"], out["osm_interdits"] = zones_osm()
    out["shom"] = shom()
    out["sources"]["shom"] = "Shom – Réglementation Navigation (Licence Ouverte 2.0)"
    try: out["zmel"] = zmel()
    except Exception as e: print("ZMEL indisponible :", e); out["zmel"] = []
    os.makedirs("data", exist_ok=True)
    json.dump(out, open("data/geo.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("taille", os.path.getsize("data/geo.json") // 1024, "Ko")


if __name__ == "__main__":
    main()
