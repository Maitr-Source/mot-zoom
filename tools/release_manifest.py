# -*- coding: utf-8 -*-
"""Manifeste de release : hashes SHA-256 épinglables (Phase 1 du plan de
certification de bout en bout).

Produit un JSON déterministe (aucun horodatage) liant : le SHA du code
(`git rev-parse HEAD` si disponible), la toolchain Lean épinglée, la
révision Mathlib du manifeste Lake, le SHA-256 du dictionnaire réel et
celui du binaire moteur s'il est présent. Ce manifeste est la source des
valeurs à passer à `--moteur-sha256` / `--dico-sha256` de `mots.py`.

Note (constat 2026-12-14) : deux relinks successifs du binaire dans le
même environnement donnent des hashes différents — le build n'est pas
bit-reproductible à ce jour. L'épinglage vaut donc pour l'artefact de
release distribué, pas comme preuve de reconstruction identique.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def sha256_fichier(chemin):
    """SHA-256 d'un fichier, lu par blocs."""
    h = hashlib.sha256()
    with open(chemin, "rb") as fichier:
        for bloc in iter(lambda: fichier.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def _chemin_relatif(chemin, racine):
    try:
        return str(Path(chemin).resolve().relative_to(Path(racine).resolve()))
    except ValueError:
        return str(chemin)


def _rev_mathlib(manifest_path):
    """Révision Mathlib lue dans `lake-manifest.json` (recherche du
    paquet `mathlib`, insensible à la casse), ou None."""
    try:
        donnees = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None

    def cherche(obj):
        if isinstance(obj, dict):
            if str(obj.get("name", "")).lower() == "mathlib" and obj.get("rev"):
                return obj["rev"]
            for v in obj.values():
                r = cherche(v)
                if r:
                    return r
        elif isinstance(obj, list):
            for v in obj:
                r = cherche(v)
                if r:
                    return r
        return None

    return cherche(donnees)


def _git_head(racine):
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(racine),
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def moteur_par_defaut(racine):
    """Binaire moteur construit localement, s'il existe."""
    base = Path(racine) / "lean" / ".lake" / "build" / "bin"
    for nom in ("mots_verifie.exe", "mots_verifie"):
        candidat = base / nom
        if candidat.is_file():
            return candidat
    return None


def manifeste(racine, moteur=None):
    """Construit le dictionnaire-manifeste pour l'arbre `racine`."""
    racine = Path(racine)
    dico = racine / "mots_fr.txt"
    toolchain_path = racine / "lean" / "lean-toolchain"
    moteur_path = Path(moteur) if moteur else moteur_par_defaut(racine)
    return {
        "git_head": _git_head(racine),
        "toolchain": (toolchain_path.read_text(encoding="utf-8").strip()
                      if toolchain_path.is_file() else None),
        "mathlib_rev": _rev_mathlib(racine / "lean" / "lake-manifest.json"),
        "dictionnaire": {
            "chemin": "mots_fr.txt",
            "sha256": sha256_fichier(dico) if dico.is_file() else None,
        },
        "moteur": ({"chemin": _chemin_relatif(moteur_path, racine),
                    "sha256": sha256_fichier(moteur_path)}
                   if moteur_path and Path(moteur_path).is_file() else None),
    }


def main(argv=None):
    parseur = argparse.ArgumentParser(
        description="Manifeste de release (hashes SHA-256).")
    parseur.add_argument("--racine", default=str(Path(__file__).resolve().parent.parent),
                         help="racine du dépôt (défaut : parent de tools/)")
    parseur.add_argument("--moteur", help="binaire moteur explicite")
    parseur.add_argument("--sortie", help="écrire le JSON dans ce fichier "
                                           "au lieu de l'écran")
    args = parseur.parse_args(argv)
    texte = json.dumps(manifeste(args.racine, args.moteur),
                       indent=2, sort_keys=True, ensure_ascii=False)
    if args.sortie:
        Path(args.sortie).write_text(texte + "\n", encoding="utf-8")
    else:
        print(texte)
    return 0


if __name__ == "__main__":
    sys.exit(main())
