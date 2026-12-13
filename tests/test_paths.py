# -*- coding: utf-8 -*-
"""Tests sur les chemins produits par ``Jeu.meilleure_suite``.

On verifie les proprietes structurelles du resultat :
- demarre par le mot de depart
- tous les mots suivants sont dans le dictionnaire
- chaque transition est legale (verifiee independamment du code teste)
- aucun mot repete
- chemin maximal (le dernier mot n'a aucun successeur non visite)

On teste aussi des cas limites. Ces tests ne modifient jamais ``mots.py``.
"""
from __future__ import annotations

import unittest

from mots import Jeu


# ---------------------------------------------------------------------------
# Verificateur independant (local au test, ne depend pas de mots.py)
# ---------------------------------------------------------------------------

def _est_suppression(avant: str, apres: str) -> bool:
    if len(apres) != len(avant) - 1:
        return False
    return any(avant[:i] + avant[i + 1 :] == apres for i in range(len(avant)))


def _est_interversion(avant: str, apres: str) -> bool:
    if len(apres) != len(avant) or apres == avant:
        return False
    diffs = [i for i, (a, b) in enumerate(zip(avant, apres)) if a != b]
    if len(diffs) != 2:
        return False
    i, j = diffs
    return avant[i] == apres[j] and avant[j] == apres[i]


def est_transition_valide(avant: str, apres: str, dictionnaire: set[str], longueur_min: int = 2) -> bool:
    """Verifie une transition selon la semantique du contrat."""
    if apres not in dictionnaire:
        return False
    if len(apres) < longueur_min:
        return False
    return _est_suppression(avant, apres) or _est_interversion(avant, apres)


def successeurs_independants(mot: str, dictionnaire: set[str], longueur_min: int = 2) -> list[str]:
    """Calcule les successeurs sans utiliser mots.py."""
    res = set()
    for i in range(len(mot)):
        cand = mot[:i] + mot[i + 1 :]
        if len(cand) >= longueur_min and cand in dictionnaire:
            res.add(cand)
    lettres = list(mot)
    for i in range(len(mot)):
        for j in range(i + 1, len(mot)):
            if lettres[i] == lettres[j]:
                continue
            lettres[i], lettres[j] = lettres[j], lettres[i]
            cand = "".join(lettres)
            lettres[i], lettres[j] = lettres[j], lettres[i]
            if cand in dictionnaire:
                res.add(cand)
    return sorted(res)


def assert_chemin_admissible(testcase: unittest.TestCase, chemin: list[str], dictionnaire: set[str],
                             depart: str, longueur_min: int = 2) -> None:
    """Assertions communes : chemin admissible selon le contrat."""
    testcase.assertIsInstance(chemin, list)
    testcase.assertGreaterEqual(len(chemin), 1)
    # Demarre par le mot de depart.
    testcase.assertEqual(chemin[0], depart)
    # Pas de repetition.
    testcase.assertEqual(len(chemin), len(set(chemin)), f"repetition dans {chemin}")
    # Tous les mots suivants sont dans le dictionnaire et respectent longueur_min.
    for mot in chemin[1:]:
        testcase.assertIn(mot, dictionnaire, f"{mot!r} absent du dictionnaire")
        testcase.assertGreaterEqual(len(mot), longueur_min,
                                    f"{mot!r} plus court que longueur_min={longueur_min}")
    # Chaque transition est legale.
    for avant, apres in zip(chemin, chemin[1:]):
        testcase.assertTrue(
            est_transition_valide(avant, apres, dictionnaire, longueur_min),
            f"transition illegale: {avant!r} -> {apres!r}",
        )
    # Le dernier mot n'a aucun successeur non visite (chemin maximal).
    dernier = chemin[-1]
    suivants = [s for s in successeurs_independants(dernier, dictionnaire, longueur_min)
                if s not in chemin]
    testcase.assertEqual(suivants, [],
                         f"le chemin n'est pas maximal: depuis {dernier!r} on peut aller vers {suivants}")


class TestCheminsJouets(unittest.TestCase):
    def test_chaine_simple_suppression(self):
        # abc -> ab -> a (avec longueur_min=1)
        dico = {"abc", "ab", "a"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("abc")
        assert_chemin_admissible(self, res, set(dico), "abc", longueur_min=1)
        self.assertEqual(len(res), 3)

    def test_interversion_puis_suppression(self):
        # "abc" peut devenir "bac" (interversion) puis "ba" (suppression)
        # puis "ab" (interversion) puis "a"/"b" (suppression) => longueur 5.
        dico = {"abc", "bac", "ba", "ab", "a", "b"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("abc")
        assert_chemin_admissible(self, res, set(dico), "abc", longueur_min=1)
        # Longueur optimale = 5 (ex: abc, bac, ba, ab, a).
        self.assertEqual(len(res), 5)

    def test_branchement_choisit_le_plus_long(self):
        # Deux branches de meme longueur : abc->ab->a et abc->ac->a.
        # Le contrat impose alors le departage lexicographique : "ab" < "ac".
        dico = {"abc", "ab", "ac", "a"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("abc")
        assert_chemin_admissible(self, res, set(dico), "abc", longueur_min=1)
        self.assertEqual(len(res), 3)
        self.assertEqual(res, ["abc", "ab", "a"])

    def test_pas_de_repetition_cycle_potentiel(self):
        # Dictionnaire avec anagrammes formant un cycle potentiel : ab <-> ba
        dico = {"ab", "ba", "a"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("ab")
        assert_chemin_admissible(self, res, set(dico), "ab", longueur_min=1)
        # meilleur: ab, ba, a ou ab, a (longueur 3)
        self.assertEqual(len(res), 3)

    def test_toutes_transitions_legales_sur_dico_plus_riche(self):
        dico = {"chat", "tcha", "tach", "hat", "ah", "ha", "a"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("chat")
        assert_chemin_admissible(self, res, set(dico), "chat", longueur_min=1)
        self.assertGreaterEqual(len(res), 2)


class TestCasLimites(unittest.TestCase):
    def test_mot_une_lettre(self):
        dico = {"a"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("a")
        self.assertEqual(res, ["a"])

    def test_mot_absent_du_dictionnaire(self):
        # Le mot de depart n'a pas besoin d'appartenir au dictionnaire.
        # Les mots suivants doivent y appartenir.
        dico = {"ab", "a"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("xyz")  # xyz absent
        # Le depart doit etre le mot donne tel quel.
        self.assertEqual(res[0], "xyz")
        # Aucun successeur possible (xyz n'a rien en commun)
        self.assertEqual(res, ["xyz"])

    def test_mot_absent_mais_successeurs_possibles(self):
        # Depart absent mais des suppressions/interversions menent dans le dico.
        # "abc" absent, mais "ab" et "bac" sont dans le dico.
        dico = {"ab", "bac", "ba", "a"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("abc")
        self.assertEqual(res[0], "abc")
        assert_chemin_admissible(self, res, set(dico), "abc", longueur_min=1)
        # Le chemin doit entrer dans le dico apres le depart.
        self.assertGreater(len(res), 1)

    def test_mot_sans_successeur(self):
        dico = {"zz", "abc"}
        jeu = Jeu(dico, longueur_min=2)
        res = jeu.meilleure_suite("zz")
        self.assertEqual(res, ["zz"])

    def test_longueur_min_3(self):
        # Avec longueur_min=3, les mots de 2 lettres sont interdits comme successeurs.
        dico = {"chat", "hat", "ah", "cha"}  # "ah" a longueur 2
        jeu = Jeu(dico, longueur_min=3)
        res = jeu.meilleure_suite("chat")
        assert_chemin_admissible(self, res, set(dico), "chat", longueur_min=3)
        # Aucun mot de longueur < 3 ne doit apparaitre apres le depart.
        for mot in res[1:]:
            self.assertGreaterEqual(len(mot), 3)
        # "cha" est accessible par suppression, "hat" aussi ; mais "ah" interdit.
        self.assertNotIn("ah", res)

    def test_longueur_min_bloque_tout(self):
        dico = {"ab", "a"}
        jeu = Jeu(dico, longueur_min=3)
        # depart de longueur 2, aucune suppression ne donne un mot >= 3.
        res = jeu.meilleure_suite("ab")
        self.assertEqual(res, ["ab"])

    def test_interversion_a_la_longueur_minimale(self):
        # A la longueur minimale exacte, la suppression est impossible (elle
        # donnerait un mot trop court) mais l'interversion reste legale : elle
        # conserve la longueur, donc la contrainte est respectee.
        dico = {"abcd", "bacd"}
        jeu = Jeu(dico, longueur_min=4)
        res = jeu.meilleure_suite("abcd")
        assert_chemin_admissible(self, res, set(dico), "abcd", longueur_min=4)
        self.assertEqual(res, ["abcd", "bacd"])

    def test_depart_deja_optimal(self):
        # Un mot sans voisin dans le dico.
        dico = {"lion", "tigre"}
        jeu = Jeu(dico, longueur_min=2)
        res = jeu.meilleure_suite("lion")
        self.assertEqual(res, ["lion"])


class TestOptimalitePetitsCas(unittest.TestCase):
    """Quelques cas ou l'on peut verifier l'optimalite a la main."""

    def test_optimum_simple(self):
        # Graphe: abc-ab-a et abc-ac-a ; les deux ont longueur 3.
        # Departage (1): mot final "a" longueur 1 - egal. (2): lexicographique
        # ascendant entre ("abc","ab","a") et ("abc","ac","a") => ("abc","ab","a").
        dico = {"abc", "ab", "ac", "a"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("abc")
        assert_chemin_admissible(self, res, set(dico), "abc", longueur_min=1)
        self.assertEqual(len(res), 3)
        # Contrat (2): suite lexicographiquement croissante = plus petit tuple.
        # Donc ("abc","ab","a") < ("abc","ac","a").
        self.assertEqual(res, ["abc", "ab", "a"])

    def test_optimum_prefere_mot_final_plus_court(self):
        # Branche A: abcd->abc->ab (len3, final "ab" len2)
        # Branche B: abcd->abd->ad (len3, final "ad" len2)
        # Branche C: abcd->abc->a (len3) n'est pas possible car abc->a retire 2 lettres.
        # Mais abcd->abd->ad->a est possible (len4) : suppression c, suppression b, suppression d.
        # Donc l'optimum est de longueur 4 et finit sur "a" (longueur 1).
        dico = {"abcd", "abc", "ab", "abd", "ad", "a"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("abcd")
        assert_chemin_admissible(self, res, set(dico), "abcd", longueur_min=1)
        self.assertEqual(len(res), 4)
        self.assertEqual(len(res[-1]), 1)  # mot final le plus court parmi les optimaux

    def test_contre_exemple_v1_corrige(self):
        # Plus petit contre-exemple connu de archive/mots_v1.py : v1 ne rendait
        # que 3 mots car il ne gardait qu'un chemin par anagramme.
        dico = {"aabc", "abac", "baac", "baca"}
        jeu = Jeu(dico, longueur_min=1)
        res = jeu.meilleure_suite("abac")
        assert_chemin_admissible(self, res, set(dico), "abac", longueur_min=1)
        self.assertEqual(len(res), 4)
        self.assertEqual(res, ["abac", "aabc", "baac", "baca"])



if __name__ == "__main__":
    unittest.main()
