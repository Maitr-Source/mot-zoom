# -*- coding: utf-8 -*-
"""Tests de bout en bout de l'exécutable natif Lean `mots_verifie`.

Le contrat d'interface est le même que pour `mots.py`
(`docs/specification.md` §10.10) : 0 = succès (y compris « hors domaine »
signalé), 2 = entrée invalide, 3 = échec du contrôle interne.
Ces tests vérifient aussi la **précedence** figée en Phase 6 : les
validations sur les seuls arguments (mot absent, `--min < 1`, hors `a-z`,
hors domaine) priment sur l'accès au fichier dictionnaire — aucun
chargement n'est tenté dans ces cas.

Nécessite le binaire construit (`lake build mots_verifie`) ; sinon,
toute la classe est sautée.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
NOM_EXE = "mots_verifie.exe" if sys.platform.startswith("win") else "mots_verifie"
EXECUTABLE = RACINE / "lean" / ".lake" / "build" / "bin" / NOM_EXE
PETIT_DICO = "abc\nac\nab\nba\n"


def _executer(args, dico_contenu=None, cwd=None):
    with tempfile.TemporaryDirectory() as dossier:
        commande = [str(EXECUTABLE)]
        if dico_contenu is not None:
            chemin = Path(dossier) / "dico.txt"
            chemin.write_text(dico_contenu, encoding="utf-8")
            commande += ["--dico", str(chemin)]
        commande += args
        resultat = subprocess.run(
            commande, capture_output=True, text=True, encoding="utf-8",
            cwd=str(cwd or dossier), timeout=120,
        )
        return resultat.returncode, resultat.stdout, resultat.stderr


def _executer_octets(args, dico_octets):
    with tempfile.TemporaryDirectory() as dossier:
        chemin = Path(dossier) / "dico.txt"
        chemin.write_bytes(dico_octets)
        commande = [str(EXECUTABLE), "--dico", str(chemin)] + args
        resultat = subprocess.run(
            commande, capture_output=True, text=True, encoding="utf-8",
            cwd=dossier, timeout=120,
        )
        return resultat.returncode, resultat.stdout, resultat.stderr


@unittest.skipUnless(EXECUTABLE.is_file(), "binaire mots_verifie absent (lake build mots_verifie)")
class TestLeanCli(unittest.TestCase):
    def test_nominal(self):
        code, sortie, erreur = _executer(
            ["chien", "--dico", str(RACINE / "lean" / "clotures" / "chien.txt")])
        self.assertEqual(code, 0, msg=erreur)
        self.assertIn("1. chien", sortie)
        self.assertIn("Suite optimale exacte", sortie)

    def test_argument_manquant_code2(self):
        # Aucun mot : erreur d'usage (code 2), sans tenter de charger le
        # dictionnaire par défaut (le cwd temporaire n'en contient pas).
        code, _, erreur = _executer([])
        self.assertEqual(code, 2)
        self.assertIn("usage", erreur)

    def test_hors_domaine_avant_chargement_code0(self):
        # Dictionnaire inexistant mais mot hors domaine : le signalement
        # hors domaine (code 0) prime, aucun accès fichier n'est tenté.
        code, sortie, _ = _executer(
            ["ab", "--min", "3", "--dico", "inexistant_xyz.txt"])
        self.assertEqual(code, 0)
        self.assertIn("hors domaine", sortie)

    def test_dico_illisible_code2(self):
        code, _, erreur = _executer(
            ["abc", "--dico", "inexistant_xyz.txt"])
        self.assertEqual(code, 2)
        self.assertIn("illisible", erreur)

    def test_dico_sans_valeur_code2(self):
        code, _, erreur = _executer(["abc", "--dico"])
        self.assertEqual(code, 2)
        self.assertIn("--dico attend", erreur)

    def test_dico_suivi_d_un_drapeau_code2(self):
        code, _, erreur = _executer(["abc", "--dico", "--min", "2"])
        self.assertEqual(code, 2)
        self.assertIn("--dico attend", erreur)

    def test_min_zero_code2(self):
        code, _, erreur = _executer(["abc", "--min", "0"], PETIT_DICO)
        self.assertEqual(code, 2)
        self.assertIn("--min", erreur)

    def test_min_non_entier_code2(self):
        code, _, erreur = _executer(["abc", "--min", "abc"], PETIT_DICO)
        self.assertEqual(code, 2)
        self.assertIn("--min", erreur)

    def test_mot_hors_alphabet_code2(self):
        code, _, _ = _executer(["abc1"], PETIT_DICO)
        self.assertEqual(code, 2)

    def test_argument_inattendu_code2(self):
        code, _, erreur = _executer(["abc", "deuxieme"], PETIT_DICO)
        self.assertEqual(code, 2)
        self.assertIn("inattendu", erreur)

    def test_strict_present_ok(self):
        code, sortie, erreur = _executer(["ab", "--strict"], PETIT_DICO)
        self.assertEqual(code, 0, msg=erreur)
        self.assertIn("1. ab", sortie)

    def test_strict_absent_code2(self):
        code, _, erreur = _executer(["abcd", "--strict"], PETIT_DICO)
        self.assertEqual(code, 2)
        self.assertIn("--strict", erreur)

    def test_dictionnaire_octets_invalides_code2(self):
        # Phase 10 (audit contradictoire) : un dictionnaire non décodable
        # en UTF-8 est rejeté en entier (code 2), sans résultat — là où
        # Python filtre ligne par ligne (divergence sûre, docs Phase 10).
        code, _, _ = _executer_octets(["abc"], b"abc\n\xff\xfezz\nacb\nab\n")
        self.assertEqual(code, 2)

    def test_dictionnaire_vide_suite_triviale(self):
        # Divergence assumée avec mots.py (qui rejette un dictionnaire vide
        # par code 2) : le moteur, fidèle au modèle, rend [start]
        # (best_empty_dict). En mode --certifie, Python rejette en amont.
        code, sortie, erreur = _executer(["abc"], "")
        self.assertEqual(code, 0, msg=erreur)
        self.assertIn("1. abc", sortie)
        self.assertIn("(0 mots)", sortie)


if __name__ == "__main__":
    unittest.main()
