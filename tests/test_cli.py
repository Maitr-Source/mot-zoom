# -*- coding: utf-8 -*-
"""Tests de bout en bout de la CLI `mots.py` (contrat d'interface figé).

On exécute le programme en sous-processus et l'on vérifie les codes de
sortie du contrat (`docs/specification.md` § 10) : 0 = succès (y compris
« hors domaine » signalé), 2 = entrée invalide. Le code 3 (échec du
contrôle interne) ne doit jamais survenir sur des entrées valides.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import mots
from mots import _executer_pile_geante, _suite_depuis_sortie_moteur, charger_dictionnaire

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

    def test_hors_domaine_avant_chargement_code0(self):
        # Précedence figée (Phase 6) : les validations sur les seuls
        # arguments priment sur l'accès au dictionnaire.
        code, sortie, _ = _executer(
            ["ab", "--min", "3", "--dico", "inexistant_xyz.txt"], None)
        self.assertEqual(code, 0)
        self.assertIn("hors domaine", sortie)

    def test_min_non_entier_code2(self):
        code, _, erreur = _executer(["abc", "--min", "abc"], PETIT_DICO)
        self.assertEqual(code, 2)

    def test_dico_sans_valeur_code2(self):
        code, _, _ = _executer(["abc", "--dico"], None)
        self.assertEqual(code, 2)

    def test_mot_espace_interieur_code2(self):
        code, _, _ = _executer(["a b"], PETIT_DICO)
        self.assertEqual(code, 2)

    def test_chargeur_illisible_code2(self):
        # Régression anomalie B : charger_dictionnaire sur un chemin absent
        # (FileNotFoundError, même branche que PermissionError/OSError) doit
        # sortir avec le code 2 du contrat, pas lever un traceback.
        with self.assertRaises(SystemExit) as contexte:
            charger_dictionnaire(RACINE / "fichier_inexistant_xyz.txt", 1)
        self.assertEqual(contexte.exception.code, 2)

    def test_chargeur_octets_invalides_filtres(self):
        # Phase 10 (audit contradictoire) : côté Python, les octets
        # indécodables en UTF-8 sont remplacés puis filtrés ligne par
        # ligne ; les lignes valides restent exploitables. Divergence
        # assumée avec le moteur Lean, qui rejette le fichier entier
        # (code 2) — voir docs/audit-mission2-phase10.md.
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "dico.txt"
            chemin.write_bytes(b"abc\n\xff\xfezz\nacb\nab\n")
            mots = charger_dictionnaire(chemin, 2)
        self.assertEqual(mots, {"abc", "acb", "ab"})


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


def _moteur_reel():
    nom = "mots_verifie.exe" if sys.platform.startswith("win") else "mots_verifie"
    candidat = RACINE / "lean" / ".lake" / "build" / "bin" / nom
    return candidat if candidat.is_file() else None


class TestCliCertifie(unittest.TestCase):
    """Chemin certifié (--certifie) : délégation au moteur Lean prouvé."""

    def test_parseur_sortie_moteur(self):
        sortie = "Dictionnaire : x (3 mots)\n\n  1. abc\n  2. ab\n  3. ba\n\nResultat : 2 operation(s)\n"
        self.assertEqual(_suite_depuis_sortie_moteur(sortie), ["abc", "ab", "ba"])
        self.assertEqual(_suite_depuis_sortie_moteur("rien\n"), [])

    def test_moteur_introuvable_code2(self):
        code, _, erreur = _executer(
            ["abc", "--certifie", "--moteur", "moteur_inexistant_xyz"], PETIT_DICO)
        self.assertEqual(code, 2)
        self.assertIn("Moteur certifie introuvable", erreur)

    def test_certifie_arbre_incompatible_code2(self):
        code, _, erreur = _executer(["abc", "--certifie", "--arbre"], PETIT_DICO)
        self.assertEqual(code, 2)
        self.assertIn("incompatibles", erreur)

    @unittest.skipUnless(_moteur_reel() is not None, "binaire mots_verifie absent")
    def test_certifie_equivalent_moteur_reel(self):
        code, sortie, erreur = _executer(["abc", "--certifie"], PETIT_DICO)
        self.assertEqual(code, 0, msg=erreur)
        self.assertIn("certifiée", sortie)
        self.assertIn("1. abc", sortie)

    def _main_avec_faux_moteur(self, resultat_moteur):
        """Exécute main() en processus avec un moteur simulé (subprocess.Popen
        remplacé, Phase 3 : exécution bornée en délai et volume) ; retourne
        le SystemExit levée ou None si succès."""
        corps = resultat_moteur

        class FauxProcessus:
            def __init__(self):
                self.stdout = io.BytesIO(corps.stdout.encode("utf-8"))
                self.stderr = io.BytesIO(corps.stderr.encode("utf-8"))

            def wait(self, timeout=None):
                return corps.returncode

            def kill(self):
                pass

        with tempfile.TemporaryDirectory() as dossier:
            dico = Path(dossier) / "dico.txt"
            dico.write_text(PETIT_DICO, encoding="utf-8")
            faux_moteur = Path(dossier) / "moteur"
            faux_moteur.write_text("", encoding="utf-8")
            argv = ["mots.py", "abc", "--dico", str(dico), "--certifie",
                    "--moteur", str(faux_moteur)]
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(mots.subprocess, "Popen",
                                      lambda *a, **k: FauxProcessus()):
                try:
                    mots.main()
                except SystemExit as sortie_e:
                    return sortie_e
            return None

    def test_desaccord_moteur_code3(self):
        # Suite admissible mais tronquée (« abc » seul) != DP (« abc, ab, ba »).
        faux = SimpleNamespace(returncode=0, stdout="  1. abc\n", stderr="")
        sortie_e = self._main_avec_faux_moteur(faux)
        self.assertIsNotNone(sortie_e)
        self.assertEqual(sortie_e.code, 3)

    def test_suite_moteur_inadmissible_code3(self):
        faux = SimpleNamespace(
            returncode=0, stdout="  1. abc\n  2. zzz\n", stderr="")
        sortie_e = self._main_avec_faux_moteur(faux)
        self.assertIsNotNone(sortie_e)
        self.assertEqual(sortie_e.code, 3)

    def test_echec_moteur_code3(self):
        faux = SimpleNamespace(returncode=2, stdout="", stderr="boom")
        sortie_e = self._main_avec_faux_moteur(faux)
        self.assertIsNotNone(sortie_e)
        self.assertEqual(sortie_e.code, 3)
