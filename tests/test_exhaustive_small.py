# -*- coding: utf-8 -*-
"""Comparaison exhaustive Python vs oracle sur TOUS les petits univers.

Pour chaque famille ci-dessous, on énumère **tous** les dictionnaires d'une
taille bornée tirés d'un univers fini de mots, tous les départs (dans
l'univers et quelques départs hors dictionnaire) et plusieurs valeurs de
`m`, et l'on exige l'égalité exacte avec l'oracle exhaustif indépendant
(`tests/reference_oracle.py` : DFS de tous les chemins simples, transitions
réimplémentées). Ce ne sont toujours pas des preuves — mais c'est une
couverture exhaustive complète du petit domaine, reproductible (~10 s).
"""

from __future__ import annotations

import itertools
import unittest

from mots import Jeu
from tests.reference_oracle import optimum


def _mots(alphabet: str, longueurs) -> list[str]:
    return [
        "".join(p)
        for longueur in longueurs
        for p in itertools.product(alphabet, repeat=longueur)
    ]


def _verifier_famille(case: unittest.TestCase, univers: list[str],
                      departs_hors: list[str], tailles_max: int,
                      longueurs_min: tuple[int, ...]) -> int:
    """Compare Jeu à l'oracle sur toute la famille ; renvoie le nb de cas."""
    departs = univers + departs_hors
    cas = 0
    for taille in range(tailles_max + 1):
        for dico_tuple in itertools.combinations(univers, taille):
            dico = set(dico_tuple)
            for m in longueurs_min:
                jeu = Jeu(dico, longueur_min=m)
                for depart in departs:
                    attendu = optimum(dico, depart, longueur_min=m)
                    obtenu = jeu.meilleure_suite(depart)
                    if obtenu != attendu:
                        case.fail(
                            f"divergence dico={sorted(dico)} depart={depart!r} "
                            f"m={m} : oracle={attendu} python={obtenu}"
                        )
                    cas += 1
    return cas


class TestExhaustifPetitsUnivers(unittest.TestCase):
    def test_alphabet2_longueurs1_a_4_dicts_jusqua_3(self):
        # Univers : 30 mots sur {a,b} ; dicts : C(30,<=3) = 4631 ;
        # departs : 34 ; m dans {1,2,3} -> ~472 000 comparaisons.
        univers = _mots("ab", (1, 2, 3, 4))
        cas = _verifier_famille(self, univers, ["c", "ca", "abc", "cba"], 3, (1, 2, 3))
        self.assertGreater(cas, 400_000)

    def test_alphabet3_longueurs2_3_dicts_jusqua_2(self):
        # Univers : 36 mots sur {a,b,c} ; dicts : C(36,<=2) = 667 ;
        # departs : 39 ; m dans {1,2} -> ~52 000 comparaisons.
        univers = _mots("abc", (2, 3))
        cas = _verifier_famille(self, univers, ["a", "abcd", "xyz"], 2, (1, 2))
        self.assertGreater(cas, 50_000)

    def test_alphabet4_longueur2_dicts_jusqua_4(self):
        # Univers : 16 mots de 2 lettres sur {a,b,c,d} ; dicts : C(16,<=4) = 2517 ;
        # departs : 18 ; m = 2 -> ~45 000 comparaisons (interversions fréquentes).
        univers = _mots("abcd", (2,))
        cas = _verifier_famille(self, univers, ["abc", "e"], 4, (2,))
        self.assertGreater(cas, 40_000)
