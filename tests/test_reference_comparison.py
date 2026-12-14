# -*- coding: utf-8 -*-
"""Comparaison entre ``mots.py`` (Jeu.meilleure_suite) et l'oracle de reference.

L'oracle (``tests.reference_oracle``) est independant de ``mots.py``.
On compare sur :
  (a) des dictionnaires jouets ecrits a la main,
  (b) des dictionnaires aleatoires reproductibles (graine fixe),
  (c) quelques cas sur le vrai dictionnaire ``mots_fr.txt`` (admissibilite
      uniquement, pas d'optimalite prouvee sur le gros dico).

IMPORTANT : les tests de (a) et (b) comparent la LONGUEUR et la SUITE EXACTE,
car le contrat fixe le departage des ex aequo. Si ``mots.py`` departage
differemment, ces tests echoueront : c'est un signal de divergence (voir
rapport), pas un bug des tests.

Ces tests ne modifient jamais ``mots.py``.
"""
from __future__ import annotations

import os
import random
import unittest

from mots import Jeu, charger_dictionnaire, normaliser
from tests.reference_oracle import optimum, est_transition_valide, successeurs as oracle_successeurs


# ---------------------------------------------------------------------------
# Verificateur d'admissibilite (independant, local)
# ---------------------------------------------------------------------------

def assert_admissible(testcase: unittest.TestCase, chemin: list[str], dictionnaire: set[str],
                      depart: str, longueur_min: int = 2) -> None:
    testcase.assertIsInstance(chemin, list)
    testcase.assertGreaterEqual(len(chemin), 1)
    testcase.assertEqual(chemin[0], depart, "le chemin doit demarrer par le mot de depart")
    testcase.assertEqual(len(chemin), len(set(chemin)), f"repetition dans le chemin: {chemin}")
    for mot in chemin[1:]:
        testcase.assertIn(mot, dictionnaire, f"{mot!r} devrait etre dans le dictionnaire")
        testcase.assertGreaterEqual(len(mot), longueur_min)
    for avant, apres in zip(chemin, chemin[1:]):
        testcase.assertTrue(
            est_transition_valide(avant, apres, dictionnaire, longueur_min),
            f"transition illegale: {avant!r} -> {apres!r}",
        )
    # Maximalite : aucun successeur non visite depuis le dernier mot.
    dernier = chemin[-1]
    suivants = [s for s in oracle_successeurs(dernier, dictionnaire, longueur_min) if s not in chemin]
    testcase.assertEqual(suivants, [], f"chemin non maximal, extensions possibles: {suivants}")


class TestReferenceJouets(unittest.TestCase):
    """Cas ecrits a la main : on compare au resultat exact de l'oracle."""

    def _assert_equal_to_oracle(self, mots, depart, longueur_min=2):
        dico = set(mots)
        attendu = optimum(dico, depart, longueur_min=longueur_min)
        obtenu = Jeu(dico, longueur_min=longueur_min).meilleure_suite(depart)
        # Admissibilite toujours verifiee (propriete de correction).
        assert_admissible(self, obtenu, dico, depart, longueur_min)
        # Comparaison exacte (longueur + departage selon contrat).
        self.assertEqual(obtenu, attendu,
                         f"divergence pour depart={depart!r}, longueur_min={longueur_min}, dico={sorted(dico)}")

    def test_chaine_lineaire(self):
        self._assert_equal_to_oracle({"abc", "ab", "a"}, "abc", longueur_min=1)

    def test_branchement(self):
        self._assert_equal_to_oracle({"abc", "ab", "ac", "a"}, "abc", longueur_min=1)

    def test_cycle_anagrammes(self):
        self._assert_equal_to_oracle({"ab", "ba", "a", "b"}, "ab", longueur_min=1)

    def test_interversion_puis_suppressions(self):
        self._assert_equal_to_oracle({"abc", "bac", "ba", "ab", "a", "b"}, "abc", longueur_min=1)

    def test_depart_absent_du_dico(self):
        # Le depart n'a pas besoin d'etre dans le dictionnaire.
        self._assert_equal_to_oracle({"ab", "a"}, "xyz", longueur_min=1)

    def test_depart_absent_avec_successeurs(self):
        self._assert_equal_to_oracle({"ab", "bac", "ba", "a"}, "abc", longueur_min=1)

    def test_mot_sans_successeur(self):
        self._assert_equal_to_oracle({"zz", "abc"}, "zz", longueur_min=2)

    def test_longueur_min_3(self):
        self._assert_equal_to_oracle({"chat", "hat", "ah", "cha", "tcha"}, "chat", longueur_min=3)

    def test_tie_break_mot_final_plus_court(self):
        # Deux chemins de meme longueur, l'un finit sur un mot plus court.
        self._assert_equal_to_oracle({"abcd", "abc", "ab", "abd", "ad", "a"}, "abcd", longueur_min=1)

    def test_tie_break_lexicographique(self):
        # Meme longueur, meme longueur finale : le contrat impose la suite
        # lexicographiquement croissante (plus petit tuple).
        # Chemins: abc->ab->a (tuple plus petit) vs abc->ac->a.
        self._assert_equal_to_oracle({"abc", "ab", "ac", "a"}, "abc", longueur_min=1)

    def test_tie_break_lexicographique_contre_exemple_min_max(self):
        # Contre-exemple minimal distinguant « plus petit tuple » et
        # « plus grand tuple » (audit des preuves 2026-12-14, §4) :
        # longueur maximale 4 et mot final de longueur 2 pour les deux
        # chemins ; seule la direction du 3e critère les départage.
        #   plus petit tuple : acb -> cab -> cba -> ba   (retenu)
        #   plus grand tuple : acb -> cab -> cba -> cb   (écarté)
        dico = {"ba", "cab", "cb", "cba"}
        obtenu = Jeu(dico, longueur_min=2).meilleure_suite("acb")
        self.assertEqual(obtenu, ["acb", "cab", "cba", "ba"])
        self.assertNotEqual(obtenu, ["acb", "cab", "cba", "cb"])

    def test_graphe_petit_diamant(self):
        dico = {"abcd", "abdc", "badc", "abd", "bad", "ab", "ba", "a", "b"}
        self._assert_equal_to_oracle(dico, "abcd", longueur_min=1)

    def test_presence_lettres_repetees(self):
        # "pomme" avec un petit dico autour.
        dico = {"pomme", "pome", "poem", "ome", "me", "em", "e", "m"}
        self._assert_equal_to_oracle(dico, "pomme", longueur_min=1)

    def test_aucun_mouvement_possible(self):
        self._assert_equal_to_oracle({"xyz"}, "xyz", longueur_min=2)


class TestReferenceAleatoire(unittest.TestCase):
    """Comparaison oracle vs mots.py sur des dictionnaires aleatoires reproductibles.

    Petits dictionnaires (alphabet de 3-4 lettres, mots de 2-5 lettres, taille <= 60)
    pour que l'oracle exhaustif termine vite.
    """

    def _gen_dict(self, rng: random.Random, alphabet: str, min_len: int, max_len: int, n: int) -> set[str]:
        mots = set()
        # On genere des mots aleatoires ; on peut aussi injecter quelques
        # voisins proches pour avoir des transitions interessantes.
        while len(mots) < n:
            l = rng.randint(min_len, max_len)
            mot = "".join(rng.choice(alphabet) for _ in range(l))
            mots.add(mot)
        return mots

    def _assert_equal_to_oracle(self, mots: set[str], depart: str, longueur_min: int = 2):
        attendu = optimum(mots, depart, longueur_min=longueur_min)
        obtenu = Jeu(set(mots), longueur_min=longueur_min).meilleure_suite(depart)
        assert_admissible(self, obtenu, set(mots), depart, longueur_min)
        self.assertEqual(obtenu, attendu,
                         f"divergence depart={depart!r} longueur_min={longueur_min}\n"
                         f"dico={sorted(mots)}\nattendu={attendu}\nobtenu={obtenu}")

    def test_aleatoire_alphabet3_len2_4(self):
        rng = random.Random(0)
        alphabet = "abc"
        for i in range(30):
            dico = self._gen_dict(rng, alphabet, 2, 4, n=25)
            depart = rng.choice(sorted(dico))
            with self.subTest(i=i, depart=depart, taille=len(dico)):
                self._assert_equal_to_oracle(dico, depart, longueur_min=2)

    def test_aleatoire_alphabet4_len2_5(self):
        rng = random.Random(1)
        alphabet = "abcd"
        for i in range(20):
            dico = self._gen_dict(rng, alphabet, 2, 5, n=40)
            depart = rng.choice(sorted(dico))
            with self.subTest(i=i, depart=depart, taille=len(dico)):
                self._assert_equal_to_oracle(dico, depart, longueur_min=2)

    def test_aleatoire_avec_depart_hors_dico(self):
        rng = random.Random(2)
        alphabet = "abc"
        for i in range(20):
            dico = self._gen_dict(rng, alphabet, 2, 4, n=30)
            # depart choisi dans l'alphabet mais pas forcement dans le dico
            l = rng.randint(2, 4)
            depart = "".join(rng.choice(alphabet) for _ in range(l))
            with self.subTest(i=i, depart=depart):
                self._assert_equal_to_oracle(dico, depart, longueur_min=2)

    def test_aleatoire_longueur_min_3(self):
        rng = random.Random(3)
        alphabet = "abcd"
        for i in range(15):
            dico = self._gen_dict(rng, alphabet, 2, 5, n=50)
            depart = rng.choice(sorted(dico))
            with self.subTest(i=i, depart=depart):
                self._assert_equal_to_oracle(dico, depart, longueur_min=3)

    def test_aleatoire_petites_tailles_exhaustif(self):
        # Dictionnaires tres petits : on verifie aussi quelques departs hors dico.
        rng = random.Random(4)
        alphabet = "ab"
        for i in range(20):
            dico = self._gen_dict(rng, alphabet, 1, 4, n=10)
            # On ne garde que a-z (deja le cas) et respecte longueur_min dans l'oracle.
            depart = rng.choice(sorted(dico))
            with self.subTest(i=i, depart=depart):
                self._assert_equal_to_oracle(dico, depart, longueur_min=1)


class TestVraiDictionnaire(unittest.TestCase):
    """Tests de non-regression sur le vrai dictionnaire.

    IMPORTANT : on ne teste PAS l'optimalite sur le gros dictionnaire (trop
    couteux pour l'oracle exhaustif). On verifie seulement :
    - que le resultat est admissible (transitions legales, pas de repetition,
      chemin maximal),
    - et, pour certains cas connus, une borne inferieure de longueur.

    Ces tests doivent rester rapides (< 2 s chacun).
    """

    @classmethod
    def setUpClass(cls):
        # Chemin du dictionnaire : a cote de la racine du projet.
        racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        chemin = os.path.join(racine, "mots_fr.txt")
        if not os.path.exists(chemin):
            raise unittest.SkipTest(f"dictionnaire introuvable: {chemin}")
        cls.dico = charger_dictionnaire(chemin, longueur_min=2)
        cls.chemin = chemin

    def _assert_admissible_reel(self, depart: str, longueur_min: int = 2):
        dico = {m for m in self.dico if len(m) >= longueur_min}
        jeu = Jeu(dico, longueur_min=longueur_min)
        res = jeu.meilleure_suite(depart)
        assert_admissible(self, res, dico, depart, longueur_min)
        return res

    def test_chien_admissible_et_longueur_minimale(self):
        # "chien" est l'exemple du sujet. On verifie l'admissibilite et une
        # borne inferieure (>= 5 mots dans le chemin, i.e. >= 4 operations)
        # pour detecter une regression grossiere.
        res = self._assert_admissible_reel("chien", longueur_min=2)
        self.assertGreaterEqual(len(res), 5,
                                f"regression possible: chemin trop court pour 'chien': {res}")

    def test_chat_admissible(self):
        # On verifie seulement l'admissibilite (pas la longueur minimale),
        # car selon le dictionnaire "chat" peut n'avoir aucun successeur.
        res = self._assert_admissible_reel("chat", longueur_min=2)
        self.assertGreaterEqual(len(res), 1)

    def test_lion_admissible(self):
        res = self._assert_admissible_reel("lion", longueur_min=2)
        self.assertGreaterEqual(len(res), 2)

    def test_mot_court_admissible(self):
        res = self._assert_admissible_reel("or", longueur_min=2)
        # "or" peut donner "os"? selon dico ; au minimum admissible.
        self.assertGreaterEqual(len(res), 1)

    def test_depart_absent_admissible(self):
        # Mot volontairement absent (avec chiffres impossible apres normalisation,
        # donc on prend une chaine plausible mais absente).
        res = self._assert_admissible_reel("zzzz", longueur_min=2)
        self.assertEqual(res[0], "zzzz")
        # admissibilite verifiee par le helper

    def test_longueur_min_3_admissible(self):
        res = self._assert_admissible_reel("chien", longueur_min=3)
        for mot in res[1:]:
            self.assertGreaterEqual(len(mot), 3)


if __name__ == "__main__":
    unittest.main()
