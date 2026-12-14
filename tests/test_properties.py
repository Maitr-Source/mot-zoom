# -*- coding: utf-8 -*-
"""Tests de propriétés (Phase 7) : énoncés universels vérifiés sur des
générations reproductibles (graines fixes), jamais présentés comme des
preuves — ils complètent les tests différentiels existants par des
invariants que l'oracle seul ne formula pas.

Propriétés couvertes :
- `normaliser` est idempotente (ν∘ν = ν) sur un corpus piégeux ;
- `charger_dictionnaire` ne produit que des mots `a-z` de longueur ≥ min,
  quelle que soit la saleté du fichier (génération seedée) ;
- le résultat de la DP est indépendant de l'ordre des lignes du
  dictionnaire, et reproductible d'une instance fraîche à l'autre ;
- toute suite renvoyée est admissible, sans répétition, à longueurs
  non croissantes, de queue incluse dans le dictionnaire (sur des
  dictionnaires aléatoires seedés).
"""
from __future__ import annotations

import os
import random
import tempfile
import unittest

from mots import Jeu, charger_dictionnaire, normaliser, verifier_suite

CORPUS_PIEGEUX = [
    "Élève", "e\u0301l\u0300ve", "İ", "ß", "ﬁ", "œuvre", "  CHIEN\t",
    "deux mots", "abc123", "l'ami", "garçon", "Z\u0301oop", "\u0301\u0302",
    "straße", "Ångström", "ﬀ", "ﬀﬀ", "ﬀ".upper(), "ǅorđe", "ΣΣΣ",
]


class TestNormaliserIdempotente(unittest.TestCase):
    def test_idempotence_corpus(self):
        for texte in CORPUS_PIEGEUX:
            with self.subTest(texte=repr(texte)):
                self.assertEqual(normaliser(normaliser(texte)), normaliser(texte))


class TestChargeurInvariants(unittest.TestCase):
    def test_invariants_sur_fichier_sale_seede(self):
        rng = random.Random(20261214)
        alphabet = "abcéèÉABZ019- \tœß"
        lignes = []
        for _ in range(300):
            n = rng.randint(0, 8)
            lignes.append("".join(rng.choice(alphabet) for _ in range(n)))
        lignes += ["abc", "ABC", "élève", "ab"]
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "dico.txt")
            with open(chemin, "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(lignes))
            for longueur_min in (1, 2, 3):
                mots = charger_dictionnaire(chemin, longueur_min)
                for mot in mots:
                    self.assertTrue(mot.isascii() and mot.isalpha() and mot.islower())
                    self.assertGreaterEqual(len(mot), longueur_min)


class TestDeterminismeEtOrdre(unittest.TestCase):
    MOTS = {"abc", "acb", "bac", "ab", "ba", "ac", "bc", "c", "chien", "chine", "ne", "en"}

    def test_independant_de_l_ordre_des_lignes(self):
        rng = random.Random(7)
        ordres = [sorted(self.MOTS), sorted(self.MOTS, reverse=True)]
        for _ in range(3):
            ordre = sorted(self.MOTS)
            rng.shuffle(ordre)
            ordres.append(ordre)
        resultats = []
        for ordre in ordres:
            with tempfile.TemporaryDirectory() as dossier:
                chemin = os.path.join(dossier, "dico.txt")
                with open(chemin, "w", encoding="utf-8", newline="\n") as f:
                    f.write("\n".join(ordre) + "\n")
                jeu = Jeu(charger_dictionnaire(chemin, 2), longueur_min=2)
                resultats.append([jeu.meilleure_suite(d) for d in ("abc", "chien", "bac")])
        for autre in resultats[1:]:
            self.assertEqual(autre, resultats[0])

    def test_reproductible_instance_fraiche(self):
        attendu = Jeu(self.MOTS, longueur_min=2).meilleure_suite("chien")
        for _ in range(5):
            self.assertEqual(
                Jeu(self.MOTS, longueur_min=2).meilleure_suite("chien"), attendu)


class TestProprietesSuitesAleatoires(unittest.TestCase):
    def test_invariants_sur_dictionnaires_seedes(self):
        rng = random.Random(99)
        univers = [a + b for a in "abcd" for b in "abcd"] + \
                  [a + b + c for a in "abc" for b in "abc" for c in "abc"]
        for _ in range(60):
            dico = set(rng.sample(univers, rng.randint(1, 14)))
            longueur_min = rng.choice([1, 2])
            depart = rng.choice(univers)
            jeu = Jeu(dico, longueur_min=longueur_min)
            suite = jeu.meilleure_suite(depart)
            self.assertEqual(suite[0], depart)
            self.assertEqual(len(suite), len(set(suite)))
            longueurs = [len(m) for m in suite]
            self.assertEqual(longueurs, sorted(longueurs, reverse=True))
            for mot in suite[1:]:
                self.assertIn(mot, dico)
                self.assertGreaterEqual(len(mot), longueur_min)
            self.assertEqual(verifier_suite(jeu, suite, depart), [])


class TestGardesPerformanceReel(unittest.TestCase):
    """Gardes déterministes (sans mesure de temps, non fragile en CI) :
    le nombre d'états explorés sur des mots réels connus est épinglé.
    Toute modification de l'algorithme qui change ces comptes doit être
    un changement conscient et documenté — c'est une garde de
    non-régression de performance, pas une borne prouvée."""

    DICO = os.path.join(os.path.dirname(__file__), "..", "mots_fr.txt")

    @classmethod
    def setUpClass(cls):
        cls.mots = charger_dictionnaire(cls.DICO, 2)

    def test_etats_epingles_amuserais(self):
        jeu = Jeu(self.mots, longueur_min=2)
        suite = jeu.meilleure_suite("amuserais")
        self.assertEqual(len(suite), 18)
        self.assertEqual(jeu.etats_examines, 104)

    def test_etats_epingles_partiels(self):
        jeu = Jeu(self.mots, longueur_min=2)
        jeu.meilleure_suite("partiels")
        self.assertEqual(jeu.etats_examines, 259)

    def test_mots_de_longueur_maximale(self):
        # Les deux seuls mots de 21 lettres du dictionnaire sont isolés.
        for mot in ("cinematographiquement", "constitutionnellement"):
            self.assertIn(mot, self.mots)
            jeu = Jeu(self.mots, longueur_min=2)
            suite = jeu.meilleure_suite(mot)
            self.assertEqual(suite, [mot])
            self.assertEqual(verifier_suite(jeu, suite, mot), [])


if __name__ == "__main__":
    unittest.main()
