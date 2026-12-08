# Ar Mor (dépôt Morvar-ch)

Page météo de navigation perso (Malamok) : vent et pression Météo-France, mer, courants Ifremer, marée SHOM.

- `index.html` : la page (publiée sur Netlify).
- `scripts/courants.py` + `.github/workflows/courants.yml` : récupèrent deux fois par jour les courants Ifremer dans `data/courants.json`.
