"""Hauteurs d'eau prévues par le Shom (modèle TOLOSA, océanogramme gratuit de data.shom.fr),
ramenées au zéro des cartes, pour la page Météo nav. Écrit data/niveaux.json."""
import json, os, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
ENTETES = {"User-Agent": "meteo-nav-perso/1.0 (github.com/poreloff/Ar-Mor)"}
SPOTS = [  # identifiant, nom, latitude, longitude
    ("crouesty", "Port du Crouesty", 47.540, -2.905),
    ("brest", "Brest (pour le coefficient)", 48.355, -4.560),
]


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=ENTETES), timeout=90) as r:
        return r.read().decode("utf-8")


def spot(la, lo):
    txt = get(f"https://services.data.shom.fr/oceano/render/text?duration=4&delta-date=0&lon={lo}&lat={la}&utc=0&lang=fr")
    zh = json.loads(get(f"https://services.data.shom.fr/oceano/data/verticalRef?lon={lo}&lat={la}&dstRef=ZH2"))
    h, s = {}, {}
    for ligne in txt.splitlines():
        if ligne.startswith("#") or ligne.count(";") < 3:
            continue
        date, _, val, src = ligne.split(";")[:4]
        if src not in ("8", "9") or val == "":
            continue
        t = datetime.strptime(date, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(PARIS).strftime("%Y-%m-%dT%H:00")
        (h if src == "9" else s)[t] = float(val)
    # hauteur au-dessus du zéro des cartes = hauteur / niveau moyen + écart niveau moyen -> zéro des cartes
    return {"zh": zh["value"], "incertitude": zh.get("uncertainness"),
            "hauteur": {t: round(v + zh["value"], 2) for t, v in h.items()},
            "surcote": {t: round(v, 2) for t, v in s.items()}}


def main():
    out = {"source": "Shom – océanogramme data.shom.fr (modèle TOLOSA, Shom et Météo-France)",
           "genere": datetime.now(timezone.utc).isoformat(timespec="minutes"), "spots": {}}
    for id_, nom, la, lo in SPOTS:
        try:
            out["spots"][id_] = {"nom": nom, "lat": la, "lon": lo, **spot(la, lo)}
            print(id_, len(out["spots"][id_]["hauteur"]), "heures")
        except Exception as e:
            print("échec", id_, e)
    if not out["spots"]:
        raise SystemExit("Aucune hauteur d'eau récupérée.")
    os.makedirs("data", exist_ok=True)
    with open("data/niveaux.json", "w") as f:
        json.dump(out, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
