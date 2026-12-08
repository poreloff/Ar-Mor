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
# Points de repli pour Brest si le premier ne renvoie rien (le modèle ne couvre pas toutes les mailles)
REPLIS = {"brest": [(48.375, -4.505), (48.36, -4.58), (48.33, -4.62), (48.30, -4.70)]}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=ENTETES), timeout=90) as r:
        return r.read().decode("utf-8")


def spot(la, lo):
    txt = get(f"https://services.data.shom.fr/oceano/render/text?duration=4&delta-date=0&lon={lo}&lat={la}&utc=0&lang=fr")
    # au-delà de 4 jours : essai de la suite (le service n'accepte que 4 jours par demande)
    for dd in (4,):
        try:
            txt += "\n" + get(f"https://services.data.shom.fr/oceano/render/text?duration=3&delta-date={dd}&lon={lo}&lat={la}&utc=0&lang=fr")
        except Exception as e:
            print("  suite indisponible", dd, e)
    zh = json.loads(get(f"https://services.data.shom.fr/oceano/data/verticalRef?lon={lo}&lat={la}&dstRef=ZH2"))
    h, s = {}, {}
    sources = {}
    for ligne in txt.splitlines():
        if ligne.startswith("#") or ligne.count(";") < 3:
            continue
        date, _, val, src = ligne.split(";")[:4]
        sources[src] = sources.get(src, 0) + 1
        if src not in ("8", "9") or val == "":
            continue
        t = datetime.strptime(date, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(PARIS).strftime("%Y-%m-%dT%H:00")
        (h if src == "9" else s)[t] = float(val)
    if not h:
        print("  sources reçues :", sources, "| début :", txt[:200].replace("\n", " "))
    # hauteur au-dessus du zéro des cartes = hauteur / niveau moyen + écart niveau moyen -> zéro des cartes
    return {"zh": zh["value"], "incertitude": zh.get("uncertainness"),
            "hauteur": {t: round(v + zh["value"], 2) for t, v in h.items()},
            "surcote": {t: round(v, 2) for t, v in s.items()}}


def main():
    out = {"source": "Shom – océanogramme data.shom.fr (modèle TOLOSA, Shom et Météo-France)",
           "genere": datetime.now(timezone.utc).isoformat(timespec="minutes"), "spots": {}}
    for id_, nom, la, lo in SPOTS:
        for la2, lo2 in [(la, lo)] + REPLIS.get(id_, []):
            try:
                d = spot(la2, lo2)
                print(id_, la2, lo2, len(d["hauteur"]), "heures")
                if d["hauteur"]:
                    out["spots"][id_] = {"nom": nom, "lat": la2, "lon": lo2, **d}
                    break
            except Exception as e:
                print("échec", id_, la2, lo2, e)
    if not out["spots"]:
        raise SystemExit("Aucune hauteur d'eau récupérée.")
    os.makedirs("data", exist_ok=True)
    with open("data/niveaux.json", "w") as f:
        json.dump(out, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
