#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare l'exécutable Lean vérifié à `mots.py` sur le vrai dictionnaire.

Pour chaque mot :

1. on calcule la **clôture atteignable** (restriction qui préserve l'optimum) ;
2. on exécute `lean/.lake/build/bin/mots_verifie[.exe]` sur cette clôture ;
3. on exécute `mots.py` sur le dictionnaire complet ;
4. on compare les suites **mot pour mot**.

Exemple :

    python tools/compare_lean.py
    python tools/compare_lean.py --words chien amuserais --min 2
    python tools/compare_lean.py --dico mots_fr.txt --lean-exe lean/.lake/build/bin/mots_verifie.exe
"""

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from mots import Jeu, charger_dictionnaire, normaliser  # noqa: E402
from tools.closure import cloture  # noqa: E402

MOTS_DEFAUT = [
    "chien", "porte", "notes", "singe", "amuserais",
    "mer", "sac", "os", "art", "nue",
    "amis", "drame", "vile", "temps", "lourd",
    "abaca", "zzz", "zzzz",
]

LIGNE_MOT = re.compile(r"^\s*(\d+)\.\s+(\S+)", re.MULTILINE)


def suite_sortie(texte, mot):
    """Extrait la suite de mots d'une sortie de `mots.py` ou de l'exécutable."""
    suite = [(int(n), m) for n, m in LIGNE_MOT.findall(texte)]
    if not suite and "impasse" in texte:
        # `mots.py` n'affiche pas de ligne numérotée pour une suite d'un mot.
        return [(1, mot)]
    return suite


def executer(commande):
    return subprocess.run(
        commande, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )


def main():
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--words", nargs="+", default=None)
    analyseur.add_argument("--dico", default=str(RACINE / "mots_fr.txt"))
    analyseur.add_argument("--min", type=int, default=2)
    analyseur.add_argument(
        "--longueur", type=int, default=None,
        help="tester tous les mots du dictionnaire de cette longueur",
    )
    analyseur.add_argument(
        "--echantillon", type=int, default=None,
        help="tester un échantillon aléatoire (graine fixe) du dictionnaire",
    )
    analyseur.add_argument(
        "--lean-exe",
        default=str(
            RACINE
            / "lean"
            / ".lake"
            / "build"
            / "bin"
            / ("mots_verifie.exe" if sys.platform.startswith("win") else "mots_verifie")
        ),
    )
    analyseur.add_argument(
        "--silencieux", action="store_true", help="n'afficher que les échecs"
    )
    options = analyseur.parse_args()

    exe = Path(options.lean_exe)
    if not exe.exists():
        sys.exit(
            f"Exécutable introuvable : {exe}\n"
            "Compile-le avec : cd lean ; lake build mots_verifie"
        )

    dictionnaire = charger_dictionnaire(options.dico, options.min)
    jeu = Jeu(dictionnaire, options.min)

    if options.longueur is not None:
        mots = sorted(m for m in dictionnaire if len(m) == options.longueur)
        if not mots:
            sys.exit(f"Aucun mot de longueur {options.longueur} dans {options.dico}.")
    elif options.echantillon is not None:
        import random

        pool = sorted(dictionnaire)
        k = min(options.echantillon, len(pool))
        mots = random.Random(0).sample(pool, k)
    elif options.words is not None:
        mots = options.words
    else:
        mots = MOTS_DEFAUT

    echecs = 0
    with tempfile.TemporaryDirectory(prefix="mots_lean_") as dossier:
        for brut in mots:
            mot = normaliser(brut)
            atteignables = cloture(jeu, mot)
            fichier = Path(dossier) / f"{mot}.txt"
            fichier.write_text(
                "".join(m + "\n" for m in sorted(atteignables)), encoding="utf-8"
            )

            lean = executer(
                [str(exe), mot, "--dico", str(fichier), "--min", str(options.min)]
            )
            python = executer(
                [
                    sys.executable,
                    str(RACINE / "mots.py"),
                    mot,
                    "--dico",
                    str(options.dico),
                    "--min",
                    str(options.min),
                ]
            )

            suite_lean = suite_sortie(lean.stdout, mot)
            suite_python = suite_sortie(python.stdout, mot)

            if "hors domaine" in lean.stdout or "hors domaine" in python.stdout:
                print(f"[HORS DOMAINE] {brut} (longueur < --min)")
                continue

            if lean.returncode != 0:
                echecs += 1
                print(f"[ERREUR] {brut} : l'exécutable Lean a échoué")
                print(lean.stderr.strip())
                continue
            if python.returncode != 0:
                echecs += 1
                print(f"[ERREUR] {brut} : mots.py a échoué")
                print(python.stderr.strip())
                continue

            if suite_lean == suite_python:
                if not options.silencieux:
                    print(
                        f"[OK] {brut:12s} : {len(suite_lean)} mot(s), "
                        f"clôture {len(atteignables)}, "
                        f"fin « {suite_lean[-1][1]} »"
                    )
            else:
                echecs += 1
                print(f"[DIVERGENCE] {brut}")
                print(f"  Lean  : {[m for _, m in suite_lean]}")
                print(f"  Python: {[m for _, m in suite_python]}")

    print()
    if echecs:
        print(f"{echecs} divergence(s) sur {len(mots)} mot(s).")
        sys.exit(1)
    print(f"Aucune divergence sur {len(mots)} mot(s).")


if __name__ == "__main__":
    main()
