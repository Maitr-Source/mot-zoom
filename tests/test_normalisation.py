# -*- coding: utf-8 -*-
"""Tests de la normalisation (R1, R2, R4) et du chargement du dictionnaire.

La normalisation est le seul endroit du programme qui dépend d'Unicode. La
spécification (`docs/specification.md` §2.1) la définit comme :

    1. minuscules ;
    2. décomposition canonique NFD ;
    3. suppression des marques non espacées (catégorie Unicode Mn) ;
    4. échec si un caractère hors de `a-z` subsiste.

Les tests ci-dessous vérifient le comportement **observé** de la fonction
`normaliser` et de `charger_dictionnaire`. Ils ne prouvent rien pour toutes
les chaînes Unicode : ils figent les cas documentés et les plus courants.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from mots import charger_dictionnaire, normaliser, sans_accents


class TestSansAccents(unittest.TestCase):
    def test_accents_aigus_graves_circonflexes(self):
        self.assertEqual(sans_accents("éèêë"), "eeee")
        self.assertEqual(sans_accents("àâä"), "aaa")
        self.assertEqual(sans_accents("îï"), "ii")
        self.assertEqual(sans_accents("ôö"), "oo")
        self.assertEqual(sans_accents("ùûü"), "uuu")

    def test_cedille_est_une_marque_combinate(self):
        # « ç » se décompose en « c » + cédille (Mn) : la cédille disparaît.
        self.assertEqual(sans_accents("ç"), "c")
        self.assertEqual(sans_accents("garçon"), "garcon")

    def test_majuscules_ne_sont_pas_touchees_ici(self):
        # `sans_accents` ne met pas en minuscules : c'est le rôle de `normaliser`.
        self.assertEqual(sans_accents("ÉLÈVE"), "ELEVE")


class TestNormaliser(unittest.TestCase):
    def test_minuscules_et_accents(self):
        self.assertEqual(normaliser("Élève"), "eleve")
        self.assertEqual(normaliser("ELEVE"), "eleve")
        self.assertEqual(normaliser("eleve"), "eleve")
        self.assertEqual(normaliser("ÉLÈVE"), "eleve")

    def test_deux_graphies_accentuees_egales(self):
        # D2 : deux graphies ne différant que par les accents sont le même mot.
        self.assertEqual(normaliser("café"), normaliser("cafe"))
        self.assertEqual(normaliser("ÇA"), normaliser("ca"))

    def test_espaces_de_bord_retires(self):
        self.assertEqual(normaliser("  chien \n"), "chien")
        self.assertEqual(normaliser("\tCHIEN\t"), "chien")

    def test_espaces_interieurs_conserves(self):
        # Le découpage en tokens est une convention d'entrée (spéc. §1) ;
        # la normalisation ne supprime que les espaces de bord.
        self.assertEqual(normaliser("deux mots"), "deux mots")
        self.assertNotEqual(normaliser("deux mots"), "deuxmots")

    def test_ligature_oe_non_translitteree(self):
        # NFD ne décompose pas « œ » : le résultat n'est pas dans a-z.
        resultat = normaliser("cœur")
        self.assertFalse(resultat.isascii())
        self.assertIn("œ", resultat)

    def test_ligature_ae_non_translitteree(self):
        resultat = normaliser("æ")
        self.assertFalse(resultat.isascii())

    def test_chiffres_et_ponctuation_inchanges(self):
        # Ni les chiffres ni la ponctuation ne sont retirés : c'est à
        # l'appelant (CLI, chargeur) de les rejeter.
        self.assertEqual(normaliser("abc123"), "abc123")
        self.assertEqual(normaliser("l'ami"), "l'ami")
        self.assertEqual(normaliser("week-end"), "week-end")

    def test_espace_insecable_ne_devient_pas_une_lettre(self):
        resultat = normaliser("a\u00a0b")  # espace insécable
        self.assertFalse(resultat.isascii())


class TestChargerDictionnaire(unittest.TestCase):
    def _charger(self, contenu, longueur_min=2):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "dico.txt")
            with open(chemin, "w", encoding="utf-8", newline="\n") as fichier:
                fichier.write(contenu)
            return charger_dictionnaire(chemin, longueur_min)

    def test_normalise_les_entrees_accentuees(self):
        dico = self._charger("élève\nÉLÈVE\neleve\n")
        self.assertEqual(dico, {"eleve"})

    def test_minuscules_ascii(self):
        dico = self._charger("CHIEN\nChien\nchien\n")
        self.assertEqual(dico, {"chien"})

    def test_ecarte_les_lignes_non_alphabétiques(self):
        dico = self._charger("abc\nab1\nab-c\na b\n--\n\n")
        self.assertEqual(dico, {"abc"})

    def test_ecarte_les_lignes_trop_courtes(self):
        dico = self._charger("a\nab\nabc\n", longueur_min=2)
        self.assertEqual(dico, {"ab", "abc"})
        dico3 = self._charger("a\nab\nabc\nabcd\n", longueur_min=3)
        self.assertEqual(dico3, {"abc", "abcd"})

    def test_ecarte_les_ligatures_non_normalisables(self):
        dico = self._charger("cœur\ncafe\n")
        self.assertEqual(dico, {"cafe"})

    def test_lignes_vides_ignorees(self):
        dico = self._charger("\n\n  \nab\n\n")
        self.assertEqual(dico, {"ab"})

    def test_doublons_fusionnes(self):
        dico = self._charger("ab\nab\nba\n")
        self.assertEqual(dico, {"ab", "ba"})

    def test_entree_mal_encodee_ignoree(self):
        """`errors="replace"` produit U+FFFD, ensuite écarté par le filtre ASCII.

        C'est une perte silencieuse, documentée dans `docs/trust-boundary.md`.
        """
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "dico.txt")
            with open(chemin, "wb") as fichier:
                fichier.write(b"ab\ncaf\xe9\ncd\n")  # 0xE9 : latin-1 non valide en UTF-8
            dico = charger_dictionnaire(chemin, 2)
        self.assertEqual(dico, {"ab", "cd"})

    def test_retourne_un_ensemble(self):
        dico = self._charger("ab\nba\n")
        self.assertIsInstance(dico, set)


if __name__ == "__main__":
    unittest.main()
