# -*- coding: utf-8 -*-
"""Tests des transitions (par_suppression, par_interversion, successeurs).

Ces tests verifient le contrat de l'API de ``mots.py`` (pas son implementation).
Ils ne modifient jamais ``mots.py``.
"""
from __future__ import annotations

import unittest

from mots import Jeu


class TestParSuppression(unittest.TestCase):
    def test_cas_simple(self):
        # "chien" -> suppressions possibles: "hien", "cien", "chen", "chin", "chie"
        # Seul "chie" est dans le dictionnaire ; "chine" est une interversion, pas une suppression.
        jeu = Jeu({"chien", "chine", "chie"}, longueur_min=2)
        self.assertEqual(sorted(jeu.par_suppression("chien")), ["chie"])

    def test_supprime_une_seule_lettre(self):
        # "chat" -> "hat"/"cat"/"cht"/"cha" mais seul "cha" et "cat" sont dans le dico
        jeu = Jeu({"cha", "cat"}, longueur_min=2)
        self.assertEqual(sorted(jeu.par_suppression("chat")), ["cat", "cha"])

    def test_lettres_repetees_elle(self):
        # "elle" : suppressions possibles -> "lle", "ele", "ele", "ell"
        # seules les formes presentes dans le dico doivent sortir, sans doublon.
        jeu = Jeu({"lle", "ele", "ell"}, longueur_min=2)
        res = jeu.par_suppression("elle")
        self.assertEqual(sorted(res), ["ele", "ell", "lle"])
        self.assertEqual(len(res), len(set(res)), "pas de doublon attendu")

    def test_lettres_repetees_pomme(self):
        # "pomme" suppressions par index: omme, pmme, pome, pome, pomm
        jeu = Jeu({"omme", "pmme", "pome", "pomm"}, longueur_min=2)
        res = jeu.par_suppression("pomme")
        self.assertEqual(sorted(res), ["omme", "pmme", "pome", "pomm"])
        self.assertEqual(len(res), len(set(res)), "pas de doublon attendu")

    def test_mot_absent_du_dictionnaire_ignore(self):
        # Les candidats doivent appartenir au dictionnaire.
        jeu = Jeu({"chien"}, longueur_min=2)
        self.assertEqual(jeu.par_suppression("chien"), [])

    def test_respect_longueur_min(self):
        # "or" -> "r", "o" : mais longueur_min=2 interdit les mots de 1 lettre.
        jeu = Jeu({"o", "r", "or"}, longueur_min=2)
        self.assertEqual(jeu.par_suppression("or"), [])
        # Avec longueur_min=1, les deux suppressions deviennent valides.
        jeu2 = Jeu({"o", "r", "or"}, longueur_min=1)
        self.assertEqual(sorted(jeu2.par_suppression("or")), ["o", "r"])

    def test_aucun_resultat_si_trop_court(self):
        jeu = Jeu({"a"}, longueur_min=2)
        self.assertEqual(jeu.par_suppression("a"), [])

    def test_pas_de_doublon_si_dico_en_liste(self):
        # Le contrat accepte set|list ; la liste peut contenir des doublons.
        jeu = Jeu(["chat", "hat", "hat"], longueur_min=2)
        res = jeu.par_suppression("chat")
        self.assertEqual(res.count("hat"), 1)


class TestParInterversion(unittest.TestCase):
    def test_cas_simple(self):
        jeu = Jeu({"chien", "chine"}, longueur_min=2)
        self.assertEqual(jeu.par_interversion("chien"), ["chine"])

    def test_interversion_lettres_identiques_ne_produit_rien(self):
        # "aa" : echanger les deux 'a' donne "aa" == mot d'origine -> interdit.
        jeu = Jeu({"aa"}, longueur_min=2)
        self.assertEqual(jeu.par_interversion("aa"), [])

    def test_lettres_repetees_elle(self):
        # "elle" (e, l, l, e) : echanges distincts utiles
        # i=0(e),j=1(l) -> "lele" ; i=0(e),j=2(l) -> "llee" ; i=0(e),j=3(e) identique
        # i=1(l),j=2(l) identique ; i=1(l),j=3(e) -> "eell" ; i=2(l),j=3(e) -> "elel"
        dico = {"lele", "llee", "eell", "elel", "elle"}
        jeu = Jeu(dico, longueur_min=2)
        res = jeu.par_interversion("elle")
        self.assertEqual(sorted(res), ["eell", "elel", "lele", "llee"])
        self.assertNotIn("elle", res)
        self.assertEqual(len(res), len(set(res)))

    def test_lettres_repetees_pomme(self):
        # Verifie l'absence de doublons sur un mot avec lettres repetees.
        # "pomme" a des 'm' et 'm' identiques ; echange m-m ne doit rien produire.
        jeu = Jeu({"poemm", "pmome", "mpome", "opmme", "mopme", "epomm", "meopm"}, longueur_min=2)
        res = jeu.par_interversion("pomme")
        self.assertEqual(len(res), len(set(res)))
        # l'echange des deux 'm' (positions 2 et 3) ne doit PAS produire "pomme"
        self.assertNotIn("pomme", res)

    def test_absence_de_doublons(self):
        # Un candidat ne doit apparaitre qu'une fois meme si atteint par plusieurs paires.
        # "abab" : echanger (0,2) (a,a) identiques ignore ; (1,3) (b,b) ignore.
        # Seuls les echanges donnant des mots differents et presents comptent.
        jeu = Jeu({"baab", "abba", "aabb", "abab"}, longueur_min=2)
        res = jeu.par_interversion("abab")
        self.assertEqual(len(res), len(set(res)))

    def test_mot_absent_du_dictionnaire_ignore(self):
        jeu = Jeu({"chien"}, longueur_min=2)
        # "niche" n'est pas dans le dico
        self.assertEqual(jeu.par_interversion("chien"), [])

    def test_respect_longueur_min_pas_applicable_directement(self):
        # Une interversion conserve la longueur. Un mot de longueur < longueur_min
        # ne peut pas etre produit par interversion a partir d'un mot plus long ;
        # mais si on intervertit un mot de longueur == longueur_min, c'est ok.
        jeu = Jeu({"ab", "ba"}, longueur_min=2)
        self.assertEqual(jeu.par_interversion("ab"), ["ba"])

    def test_aucune_interversion_sur_mot_une_lettre(self):
        jeu = Jeu({"a"}, longueur_min=1)
        self.assertEqual(jeu.par_interversion("a"), [])


class TestSuccesseurs(unittest.TestCase):
    def test_union_sans_doublon(self):
        # Construction artificielle : un meme mot ne doit pas apparaitre deux fois.
        # (improbable via operations differentes car longueurs differentes, mais le
        # contrat l'exige explicitement.)
        jeu = Jeu({"abc", "bac", "ab"}, longueur_min=2)
        res = jeu.successeurs("abc")
        self.assertEqual(len(res), len(set(res)))
        self.assertIn("bac", res)  # interversion
        self.assertIn("ab", res)   # suppression

    def test_successeurs_incluent_interversion_et_suppression(self):
        jeu = Jeu({"chine", "chie", "chien"}, longueur_min=2)
        res = jeu.successeurs("chien")
        self.assertEqual(sorted(res), ["chie", "chine"])

    def test_aucun_successeur(self):
        jeu = Jeu({"xyz"}, longueur_min=2)
        self.assertEqual(jeu.successeurs("xyz"), [])


if __name__ == "__main__":
    unittest.main()
