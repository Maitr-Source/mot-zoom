# -*- coding: utf-8 -*-
"""
Oracle de reference INDEPENDANT de ``mots.py``.

Ce module reimplemente les regles du jeu a partir de la semantique decrite
dans le contrat (plan de verification formelle). Il n'importe JAMAIS ``mots.py``.

Destine a de PETITS dictionnaires (<= 300 mots, mots <= 6 lettres) car il
enumerera tous les chemins simples par recherche exhaustive (DFS).
"""

from __future__ import annotations

from typing import Iterable, List, Sequence, Set


def _est_suppression(avant: str, apres: str) -> bool:
    """Vrai si ``apres`` s'obtient en retirant exactement une lettre de ``avant``."""
    if len(apres) != len(avant) - 1:
        return False
    # Il doit exister un indice i tel que avant[:i] + avant[i+1:] == apres.
    for i in range(len(avant)):
        if avant[:i] + avant[i + 1 :] == apres:
            return True
    return False


def _est_interversion(avant: str, apres: str) -> bool:
    """Vrai si ``apres`` s'obtient en echangeant deux positions distinctes i != j
    de ``avant`` (avec avant[i] != avant[j], sinon apres == avant)."""
    if len(apres) != len(avant):
        return False
    if apres == avant:
        return False
    # Positions qui different.
    diffs = [i for i, (a, b) in enumerate(zip(avant, apres)) if a != b]
    if len(diffs) != 2:
        return False
    i, j = diffs
    # Les deux positions doivent etre echangees.
    return avant[i] == apres[j] and avant[j] == apres[i]


def est_transition_valide(avant: str, apres: str, dictionnaire: Set[str], longueur_min: int = 2) -> bool:
    """Une transition a -> b est valide SSI :
    - SUPPRESSION : il existe i tel que b == a[:i] + a[i+1:], b dans dictionnaire,
      len(b) >= longueur_min ;
    - INTERVERSION : b s'obtient en echangeant deux positions distinctes i != j de a
      (a[i] != a[j] necessaire pour que b != a), et b dans dictionnaire.

    Le mot de depart n'a pas besoin d'appartenir au dictionnaire ; cette fonction
    ne verifie que la transition elle-meme (donc ``apres`` doit etre dans le dico).
    """
    if apres not in dictionnaire:
        return False
    if len(apres) < longueur_min:
        return False
    return _est_suppression(avant, apres) or _est_interversion(avant, apres)


def successeurs(mot: str, dictionnaire: Set[str], longueur_min: int = 2) -> List[str]:
    """Tous les mots du dictionnaire atteignables en une operation valide depuis ``mot``.

    Retourne une liste sans doublon. L'ordre est deterministe (tri lexicographique)
    pour rendre les tests reproductibles ; le contrat n'impose pas d'ordre.
    """
    res: Set[str] = set()
    # Suppressions : retirer exactement une lettre.
    for i in range(len(mot)):
        cand = mot[:i] + mot[i + 1 :]
        if len(cand) >= longueur_min and cand in dictionnaire and cand != mot:
            res.add(cand)
    # Interversions : echanger deux positions distinctes.
    lettres = list(mot)
    for i in range(len(mot)):
        for j in range(i + 1, len(mot)):
            if lettres[i] == lettres[j]:
                continue  # echanger deux lettres identiques ne change rien
            lettres[i], lettres[j] = lettres[j], lettres[i]
            cand = "".join(lettres)
            lettres[i], lettres[j] = lettres[j], lettres[i]
            if cand in dictionnaire and cand != mot and len(cand) >= longueur_min:
                res.add(cand)
    return sorted(res)


def _cle(suite: Sequence[str]):
    """Cle de comparaison pour l'optimalite.

    Contrat (reference) :
    - maximiser len(chemin)
    - departage des ex aequo, dans cet ordre :
      (1) mot final le plus court
      (2) suite lexicographiquement croissante en comparant les tuples de mots

    Interpretation de (2) : "lexicographiquement croissante" = on prefere la plus
    petite suite dans l'ordre lexicographique (ordre ascendant). Concretement,
    entre deux suites a egalite sur (1), on choisit celle dont le tuple de mots
    est le plus petit.
    """
    # On renvoie une cle utilisable avec max() en inversant le sens de (2).
    # Pour preferer le tuple le plus petit, on utilise un tuple "negatif"
    # impossible directement ; on compare donc manuellement dans _est_meilleur.
    return (len(suite), -len(suite[-1]))


def _est_meilleur(candidat: Sequence[str], meilleur: Sequence[str] | None) -> bool:
    """Vrai si ``candidat`` est strictement meilleur que ``meilleur`` selon le contrat."""
    if meilleur is None:
        return True
    if len(candidat) != len(meilleur):
        return len(candidat) > len(meilleur)
    # (1) mot final le plus court
    if len(candidat[-1]) != len(meilleur[-1]):
        return len(candidat[-1]) < len(meilleur[-1])
    # (2) suite lexicographiquement croissante (plus petite d'abord)
    return tuple(candidat) < tuple(meilleur)


def optimum(mots: Iterable[str], depart: str, longueur_min: int = 2) -> List[str]:
    """Retourne le chemin optimal exact depuis ``depart``.

    Recherche exhaustive de TOUS les chemins simples (DFS) sur le dictionnaire
    fini ``mots``. Le mot de depart n'a pas besoin d'appartenir au dictionnaire.
    Tous les mots suivants doivent y appartenir. Un chemin ne contient jamais
    deux fois le meme mot.

    Optimalite :
    - maximiser len(chemin)
    - departage : (1) mot final le plus court, (2) suite lexicographiquement
      croissante en comparant les tuples de mots.

    Destine aux petits dictionnaires (<= 300 mots, mots <= 6 lettres).
    """
    dictionnaire: Set[str] = set(mots)
    # Le depart est autorise meme s'il n'est pas dans le dictionnaire.
    # On ne l'ajoute pas au dictionnaire : seuls les successeurs doivent y etre.
    meilleur: List[str] | None = None

    def dfs(chemin: List[str]) -> None:
        nonlocal meilleur
        courant = chemin[-1]
        suivants = successeurs(courant, dictionnaire, longueur_min)
        # On ne garde que les mots non encore visites.
        suivants = [s for s in suivants if s not in chemin]
        if not suivants:
            # Chemin maximal (ne peut plus etre etendu) : candidat pour l'optimum.
            if _est_meilleur(chemin, meilleur):
                meilleur = list(chemin)
            return
        for s in suivants:
            chemin.append(s)
            dfs(chemin)
            chemin.pop()

    dfs([depart])
    # meilleur ne peut pas etre None car [depart] est toujours un chemin valide.
    assert meilleur is not None
    return meilleur
