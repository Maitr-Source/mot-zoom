# -*- coding: utf-8 -*-
"""Vérification croisée sur le VRAI dictionnaire : DP exacte vs force brute.

La force brute énumère *tous les chemins simples* par DFS, sans aucune
mémoïsation ni factorisation d'état : elle est donc indépendante de la
structure de la programmation dynamique de `mots.py`.

On la limite aux mots de 4 et 5 lettres (plus un échantillon des longueurs
supérieures), là où l'énumération reste instantanée.

Ce n'est PAS une preuve : c'est une validation empirique reproductible.
Voir `docs/trust-boundary.md`.

Exécution :
    python tests/crosscheck_real_dict.py
"""

import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

import mots  # noqa: E402


def mieux(a, b):
    """Même ordre que `Jeu._meilleure_de` : longueur, mot final, lexico."""
    if len(a) != len(b):
        return len(a) > len(b)
    if len(a[-1]) != len(b[-1]):
        return len(a[-1]) < len(b[-1])
    return tuple(a) < tuple(b)


def force_brute(jeu, depart, budget=20_000_000):
    """Meilleure suite par énumération exhaustive des chemins simples."""
    budget = [budget]
    meilleur = [depart]
    chemin = [depart]
    dedans = {depart}

    def dfs(courant):
        if budget[0] <= 0:
            return
        budget[0] -= 1
        if mieux(chemin, meilleur):
            meilleur[:] = chemin
        for voisin in jeu.successeurs(courant):
            if voisin in dedans:
                continue
            dedans.add(voisin)
            chemin.append(voisin)
            dfs(voisin)
            chemin.pop()
            dedans.discard(voisin)

    dfs(depart)
    return meilleur, budget[0] > 0


def comparer(jeu, liste, etiquette):
    debut = time.perf_counter()
    ecarts = 0
    epuises = 0
    for mot in liste:
        attendu, complet = force_brute(jeu, mot)
        obtenu = jeu.meilleure_suite(mot)
        if not complet:
            epuises += 1
        if tuple(obtenu) != tuple(attendu):
            ecarts += 1
            print(f"  DIVERGENCE {mot}: dp={obtenu} | brute={attendu}")
    duree = time.perf_counter() - debut
    print(f"{etiquette}: {len(liste)} mots | ecarts={ecarts} | "
          f"budgets epuises={epuises} | {duree:.1f}s")
    return ecarts, epuises


def principal():
    dico = RACINE / "mots_fr.txt"
    if not dico.is_file():
        sys.exit(f"Dictionnaire introuvable : {dico}")

    dictionnaire = mots.charger_dictionnaire(dico, 2)
    jeu = mots.Jeu(dictionnaire)

    total_ecarts = 0
    total_epuises = 0

    for longueur, pas in ((4, 1), (5, 1), (6, 1), (7, 100), (8, 500)):
        liste = sorted(w for w in dictionnaire if len(w) == longueur)[::pas]
        if not liste:
            continue
        ecarts, epuises = comparer(
            jeu, liste, f"longueur {longueur} (1 mot sur {pas})")
        total_ecarts += ecarts
        total_epuises += epuises

    print()
    if total_epuises:
        print(f"ATTENTION : {total_epuises} recherche(s) ont epuise le budget ;")
        print("ces cas ne prouvent rien (resultat potentiellement tronque).")
    if total_ecarts:
        print(f"ECHEC : {total_ecarts} divergence(s) entre la DP et la force brute.")
        sys.exit(1)
    print("OK : aucune divergence observee sur les cas testes.")
    print("(Validation empirique, pas une preuve universelle.)")


if __name__ == "__main__":
    principal()
