"""Superpose des dossiers de tuiles XYZ : les suivants (plus précis) par-dessus les premiers. Usage : fusion_tuiles.py sortie dossier1 dossier2 ..."""
import os, sys, shutil
from PIL import Image
sortie, sources = sys.argv[1], sys.argv[2:]
n = 0
for src in sources:
    for racine, _, fichiers in os.walk(src):
        for f in fichiers:
            if not f.endswith(".png"): continue
            a = os.path.join(racine, f); rel = os.path.relpath(a, src); c = os.path.join(sortie, rel)
            os.makedirs(os.path.dirname(c), exist_ok=True)
            if os.path.exists(c):
                fond = Image.open(c).convert("RGBA"); dessus = Image.open(a).convert("RGBA")
                Image.alpha_composite(fond, dessus).save(c, optimize=True); n += 1
            else:
                shutil.copy(a, c)
print("tuiles superposées :", n)
