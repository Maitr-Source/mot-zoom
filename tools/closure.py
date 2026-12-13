#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Écrit la **clôture atteignable** depuis un mot, pour exécuter `lean/Check.lean`.

Un chemin admissible ne quitte jamais la clôture des mots atteignables depuis le
départ. Restreindre le dictionnaire à cette clôture préserve donc l'optimum :
la suite optimale calculée sur la clôture est identique à celle calculée sur le
dictionnaire complet.

Exemple :

    python tools/closure.py chien --out lean/cloture_chien.txt
    cd lean
    lake env lean --run Check.lean chien    # avec MOTS_DICO=cloture_chien.txt
"""

import argparse
import sys
from collections import deque
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from mots import Jeu, charger_dictionnaire, normaliser  # noqa: E402


def cloture(jeu, depart):
    vus = {depart}
    file = deque([depart])
    while file:
        mot = file.popleft()
        for suivant in jeu.successeurs(mot):
            if suivant not in vus:
                vus.add(suivant)
                file.append(suivant)
    return vus


def main():
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("mot", help="mot de départ")
    analyseur.add_argument("--dico", default=str(RACINE / "mots_fr.txt"))
    analyseur.add_argument("--min", type=int, default=2)
    analyseur.add_argument("--out", required=True, help="fichier de sortie")
    options = analyseur.parse_args()

    depart = normaliser(options.mot)
    dictionnaire = charger_dictionnaire(options.dico, options.min)
    jeu = Jeu(dictionnaire, options.min)
    atteignables = cloture(jeu, depart)

    with open(options.out, "w", encoding="utf-8", newline="\n") as fichier:
        for mot in sorted(atteignables):
            fichier.write(mot + "\n")

    print(f"{len(atteignables)} mot(s) atteignable(s) depuis « {depart} » -> {options.out}")


if __name__ == "__main__":
    main()
