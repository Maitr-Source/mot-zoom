# -*- coding: utf-8 -*-
"""Tests de bout en bout de la CLI `mots.py` (contrat d'interface figé).

On exécute le programme en sous-processus et l'on vérifie les codes de
sortie du contrat (`docs/specification.md` § 10) : 0 = succès (y compris
« hors domaine » signalé), 2 = entrée invalide. Le code 3 (échec du
contrôle interne) ne doit jamais survenir sur des entrées valides.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from mots import _executer_pile_geante, charger_dictionnaire

RACINE = Path(__file__).resolve().parent.parent
PROGRAMME = RACINE / "mots.py"

PETIT_DICO = "abc\nac\nc\nab\nba\n"


def _executer(args, dico_contenu=None, env=None):
    """Lance la CLI ; retourne (code, stdout, stderr)."""
    with tempfile.TemporaryDirectory() as dossier:
        commande = [sys.executable, "-B", str(PROGRAMME)]
        if dico_contenu is not None:
            chemin = Path(dossier) / "dico.txt"
            chemin.write_text(dico_contenu, encoding="utf-8")
            commande += ["--dico", str(chemin)]
        commande += args
        environ = dict(os.environ)
        if env is not None:
            environ.update(env)
        resultat = subprocess.run(
            commande, capture_output=True, text=True, encoding="utf-8",
            cwd=RACINE, env=environ, timeout=120,
        )
        return resultat.returncode, resultat.stdout, resultat.stderr


class TestCliNominal(unittest.TestCase):
    def test_suite_simple(self):
        code, sortie, _ = _executer(["abc"], PETIT_DICO)
        self.assertEqual(code, 0)
        self.assertIn("1. abc", sortie)
        self.assertIn("Suite optimale exacte", sortie)

    def test_depart_accentue_normalise(self):
        # « àbc » se normalise en « abc » (D2) et doit réussir.
        code, sortie, _ = _executer(["àbc"], PETIT_DICO)
        self.assertEqual(code, 0)
        self.assertIn("« abc »", sortie)

    def test_hors_domaine_code_zero(self):
        code, sortie, _ = _executer(["ab", "--min", "3"], PETIT_DICO)
        self.assertEqual(code, 0)
        self.assertIn("hors domaine", sortie)

    def test_strict_present_ok(self):
        code, sortie, _ = _executer(["abc", "--strict"], PETIT_DICO)
        self.assertEqual(code, 0)

    def test_strict_absent_code2(self):
        code, sortie, erreur = _executer(["abcd", "--strict"], PETIT_DICO)
        self.assertEqual(code, 2)
        self.assertIn("--strict", erreur)
        self.assertNotIn("Suite optimale", sortie)


class TestCliEntreesInvalides(unittest.TestCase):
    def test_min_zero_code2(self):
        code, _, erreur = _executer(["abc", "--min", "0"], PETIT_DICO)
        self.assertEqual(code, 2)
        self.assertIn("--min", erreur)

    def test_plafond_negatif_code2(self):
        code, _, erreur = _executer(["abc", "--arbre", "--plafond", "-1"], PETIT_DICO)
        self.assertEqual(code, 2)
        self.assertIn("--plafond", erreur)

    def test_mot_avec_chiffre_code2(self):
        code, _, erreur = _executer(["abc1"], PETIT_DICO)
        self.assertEqual(code, 2)

    def test_mot_ligature_code2(self):
        # « œ » n'est pas décomposable en a-z : normalisation indéfinie.
        code, _, _ = _executer(["cœur"], PETIT_DICO)
        self.assertEqual(code, 2)

    def test_dico_introuvable_code2(self):
        code, _, erreur = _executer(
            ["abc", "--dico", "fichier_inexistant_xyz.txt"], None)
        self.assertEqual(code, 2)
        self.assertIn("introuvable", erreur)

    def test_argument_manquant_code2(self):
        # Régression anomalie A : aucun mot fourni => entrée invalide (code 2),
        # jamais le code 0 d'un succès.
        code, sortie, erreur = _executer([], PETIT_DICO)
        self.assertEqual(code, 2)
        self.assertIn("Aucun mot de depart", erreur)
        self.assertNotIn("Suite optimale", sortie)

    def test_mot_vide_code2(self):
        code, _, _ = _executer([""], PETIT_DICO)
        self.assertEqual(code, 2)

    def test_dico_repertoire_code2(self):
        # Un répertoire passé en dictionnaire est rejeté proprement (code 2).
        code, _, erreur = _executer(["abc", "--dico", str(RACINE / "tests")], None)
        self.assertEqual(code, 2)
        self.assertIn("introuvable", erreur)

    def test_dico_vide_code2(self):
        code, _, erreur = _executer(["abc"], "")
        self.assertEqual(code, 2)
        self.assertIn("aucun mot exploitable", erreur)

    def test_chargeur_illisible_code2(self):
        # Régression anomalie B : charger_dictionnaire sur un chemin absent
        # (FileNotFoundError, même branche que PermissionError/OSError) doit
        # sortir avec le code 2 du contrat, pas lever un traceback.
        with self.assertRaises(SystemExit) as contexte:
            charger_dictionnaire(RACINE / "fichier_inexistant_xyz.txt", 1)
        self.assertEqual(contexte.exception.code, 2)


class TestCliArbre(unittest.TestCase):
    DICO_RICHE = "abc\nacb\nbac\nab\nba\nac\nbc\nc\n"

    def test_arbre_complet_signale(self):
        code, sortie, _ = _executer(["abc", "--arbre"], self.DICO_RICHE)
        self.assertEqual(code, 0)
        self.assertIn("(liste complete)", sortie)

    def test_arbre_tronque_signale(self):
        code, sortie, _ = _executer(
            ["abc", "--arbre", "--plafond", "1"], self.DICO_RICHE)
        self.assertEqual(code, 0)
        self.assertIn("ATTENTION", sortie)
        self.assertIn("tronquee", sortie)


class TestDeterminismeCli(unittest.TestCase):
    def test_sorties_identiques_hashseed_variable(self):
        # On compare à partir de la suite affichée : l'en-tête contient le
        # chemin du fichier temporaire, qui change à chaque exécution.
        def depuis_suite(sortie):
            marqueur = sortie.index("  1. abc")
            return sortie[marqueur:]

        sorties = []
        for graine in ("0", "1", "42"):
            code, sortie, _ = _executer(
                ["abc"], TestCliArbre.DICO_RICHE, env={"PYTHONHASHSEED": graine})
            self.assertEqual(code, 0)
            sorties.append(depuis_suite(sortie))
        self.assertEqual(sorties[0], sorties[1])
        self.assertEqual(sorties[1], sorties[2])


class TestPileGeante(unittest.TestCase):
    def test_recursion_profonde_via_helper(self):
        def compter(n):
            return 1 + compter(n - 1) if n > 0 else 0

        self.assertEqual(_executer_pile_geante(lambda: compter(5000), 5000), 5000)

    def test_chaine_profonde_cli(self):
        # Chaîne de suppressions a^1100 -> a^1099 -> ... -> aa : profondeur
        # 1099 > limite par défaut (1000). Sans la pile géante : RecursionError.
        dico = "".join("a" * k + "\n" for k in range(2, 1101))
        code, sortie, erreur = _executer(["a" * 1100], dico)
        self.assertEqual(code, 0, msg=erreur)
        self.assertIn("1098 operation(s)", sortie)
