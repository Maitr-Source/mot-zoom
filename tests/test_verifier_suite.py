# -*- coding: utf-8 -*-
"""Tests du contrôle défensif `verifier_suite` et de `decrire_etape`.

`verifier_suite` est le garde-fou exécuté avant tout affichage : si
l'algorithme produisait une suite inadmissible, le programme doit le signaler
au lieu de la présenter comme valide (voir `docs/trust-boundary.md`).

On teste donc qu'il **détecte** chaque classe de défaut, et qu'il **ne
signale rien** sur une suite correcte. Un test du garde-fou ne prouve pas que
l'algorithme est correct ; il prouve seulement que le garde-fou réagit.
"""
from __future__ import annotations

import unittest

from mots import Jeu, decrire_etape, verifier_suite


class TestVerifierSuiteAccepte(unittest.TestCase):
    def test_suite_correcte(self):
        jeu = Jeu({"abc", "ab", "a"}, longueur_min=1)
        suite = jeu.meilleure_suite("abc")
        self.assertEqual(verifier_suite(jeu, suite, "abc"), [])

    def test_suite_correcte_avec_interversion(self):
        jeu = Jeu({"chien", "chine", "chie"}, longueur_min=2)
        suite = jeu.meilleure_suite("chien")
        self.assertEqual(verifier_suite(jeu, suite, "chien"), [])

    def test_un_seul_mot(self):
        jeu = Jeu({"xyz"}, longueur_min=2)
        self.assertEqual(verifier_suite(jeu, ["xyz"], "xyz"), [])

    def test_depart_hors_dico_accepte_par_defaut(self):
        jeu = Jeu({"ab", "a"}, longueur_min=1)
        self.assertEqual(verifier_suite(jeu, ["abc", "ab", "a"], "abc"), [])

    def test_depart_hors_dico_refuse_en_mode_strict(self):
        jeu = Jeu({"ab", "a"}, longueur_min=1)
        problemes = verifier_suite(jeu, ["abc", "ab", "a"], "abc", exiger_depart=True)
        self.assertTrue(problemes)
        self.assertTrue(any("depart" in p for p in problemes))


class TestVerifierSuiteDetecte(unittest.TestCase):
    def test_suite_vide(self):
        jeu = Jeu({"ab"}, longueur_min=2)
        self.assertEqual(verifier_suite(jeu, [], "ab"), ["suite vide"])

    def test_mauvais_premier_mot(self):
        jeu = Jeu({"ab", "a"}, longueur_min=1)
        problemes = verifier_suite(jeu, ["ba", "a"], "ab")
        self.assertTrue(any("premier mot" in p for p in problemes))

    def test_mot_absent_du_dictionnaire(self):
        jeu = Jeu({"ab", "a"}, longueur_min=1)
        problemes = verifier_suite(jeu, ["ab", "zz"], "ab")
        self.assertTrue(any("dictionnaire" in p for p in problemes))

    def test_repetition(self):
        jeu = Jeu({"ab", "ba", "a"}, longueur_min=1)
        problemes = verifier_suite(jeu, ["ab", "ba", "ab", "a"], "ab")
        self.assertTrue(any("repete" in p for p in problemes))

    def test_transition_illegale(self):
        # "ab" -> "cd" n'est ni une suppression ni une interversion.
        jeu = Jeu({"ab", "cd"}, longueur_min=2)
        problemes = verifier_suite(jeu, ["ab", "cd"], "ab")
        self.assertTrue(any("illegale" in p for p in problemes))


class TestDecrireEtape(unittest.TestCase):
    def test_suppression(self):
        self.assertEqual(decrire_etape("chien", "hien"),
                         "on supprime « c » (lettre 1)")
        self.assertEqual(decrire_etape("chien", "chin"),
                         "on supprime « e » (lettre 4)")

    def test_interversion(self):
        self.assertEqual(decrire_etape("chien", "chine"),
                         "on echange « e » et « n » (lettres 4 et 5)")
        self.assertEqual(decrire_etape("ab", "ba"),
                         "on echange « a » et « b » (lettres 1 et 2)")

    def test_mot_inchange(self):
        # Cas anormal, mais la fonction ne doit pas lever d'exception.
        self.assertEqual(decrire_etape("ab", "ab"), "operation inconnue")


if __name__ == "__main__":
    unittest.main()
