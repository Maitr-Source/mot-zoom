# -*- coding: utf-8 -*-
"""Balayage de tous les mots du dictionnaire : admissibilité et coût.

Ce script ne prouve pas l'optimalité. Il vérifie, sur *chaque* mot de départ du
dictionnaire fourni :

  * que la suite renvoyée par `Jeu.meilleure_suite` est admissible (départ,
    transitions légales, absence de répétition, mots dans le dictionnaire) ;
  * le coût réel (temps, nombre d'états) et la plus longue suite trouvée.

Exécution :
    python tests/scan_all_words.py
"""

import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

import mots  # noqa: E402


def principal():
    dico = RACINE / "mots_fr.txt"
    if not dico.is_file():
        sys.exit(f"Dictionnaire introuvable : {dico}")

    dictionnaire = mots.charger_dictionnaire(dico, 2)
    jeu = mots.Jeu(dictionnaire)

    pire_temps = (0.0, None)
    pire_etats = (0, None)
    plus_longue = (0, None, None)
    erreurs = []
    debut = time.perf_counter()

    for mot in sorted(dictionnaire):
        # On vide le cache pour mesurer le coût RÉEL d'un mot isolé (sinon le
        # partage de cache entre départs fausse le nombre d'états).
        jeu._memo.clear()

        t0 = time.perf_counter()
        suite = jeu.meilleure_suite(mot)
        duree = time.perf_counter() - t0

        if duree > pire_temps[0]:
            pire_temps = (duree, mot)
        if jeu.etats_examines > pire_etats[0]:
            pire_etats = (jeu.etats_examines, mot)
        if len(suite) > plus_longue[0]:
            plus_longue = (len(suite), mot, suite)

        problemes = mots.verifier_suite(jeu, suite, mot)
        if problemes:
            erreurs.append((mot, problemes))
            if len(erreurs) <= 5:
                print(f"ERREUR {mot} : {problemes}")

    total = time.perf_counter() - debut
    print(f"mots balayés            : {len(dictionnaire)}")
    print(f"durée totale            : {total:.1f}s")
    print(f"pire temps              : {pire_temps[0] * 1000:.1f} ms ({pire_temps[1]})")
    print(f"pire nombre d'états     : {pire_etats[0]} ({pire_etats[1]})")
    print(f"plus longue suite       : {plus_longue[0]} mots depuis {plus_longue[1]}")
    print(f"  {' > '.join(plus_longue[2])}")
    print(f"suites non admissibles  : {len(erreurs)}")

    if erreurs:
        sys.exit(1)
    print("OK : toutes les suites renvoyées sont admissibles.")
    print("(Admissibilité seulement ; l'optimalité n'est pas vérifiée ici.)")


if __name__ == "__main__":
    principal()
