# -*- coding: utf-8 -*-
"""Tests des options d'authentification SHA-256 (Phases 3-4 du plan de
certification de bout en bout) : `--moteur-sha256`, `--dico-sha256`,
parseur strict de la sortie du moteur."""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from mots import _suite_depuis_sortie_moteur, charger_dictionnaire_octets  # noqa: E402

PETIT_DICO = "abc\nab\nba\nbc\n"


def _executer(argv, dico_texte=PETIT_DICO):
    with tempfile.TemporaryDirectory() as dossier:
        dico = Path(dossier) / "dico.txt"
        dico.write_bytes(dico_texte.encode("utf-8")
                         if isinstance(dico_texte, str) else dico_texte)
        rel = [a.replace("{DICO}", str(dico)) for a in argv]
        r = subprocess.run([sys.executable, str(RACINE / "mots.py"), *rel],
                           capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout, r.stderr


def _sha(texte):
    if isinstance(texte, str):
        texte = texte.encode("utf-8")
    return hashlib.sha256(texte).hexdigest()


def _moteur_reel():
    nom = "mots_verifie.exe" if sys.platform.startswith("win") else "mots_verifie"
    candidat = RACINE / "lean" / ".lake" / "build" / "bin" / nom
    return candidat if candidat.is_file() else None


class TestParseurStrict(unittest.TestCase):
    def test_trou_numerotation_rejete(self):
        self.assertEqual(_suite_depuis_sortie_moteur("  1. abc\n  3. ba\n"), [])

    def test_doublon_rejete(self):
        self.assertEqual(_suite_depuis_sortie_moteur("  1. abc\n  1. ab\n"), [])

    def test_depart_non_un_rejete(self):
        self.assertEqual(_suite_depuis_sortie_moteur("  2. abc\n"), [])

    def test_mot_hors_alphabet_rejete(self):
        self.assertEqual(_suite_depuis_sortie_moteur("  1. Abc\n"), [])
        self.assertEqual(_suite_depuis_sortie_moteur("  1. abc1\n"), [])

    def test_sequence_nominale(self):
        sortie = "tête\n  1. abc\n  2. ab\nqueue\n"
        self.assertEqual(_suite_depuis_sortie_moteur(sortie), ["abc", "ab"])


class TestDicoSha256(unittest.TestCase):
    def test_sha_correct_accepte(self):
        code, sortie, erreur = _executer(
            ["abc", "--dico", "{DICO}", "--dico-sha256", _sha(PETIT_DICO)])
        self.assertEqual(code, 0, msg=erreur)
        self.assertIn("1. abc", sortie)

    def test_sha_incorrect_code2(self):
        code, sortie, erreur = _executer(
            ["abc", "--dico", "{DICO}", "--dico-sha256", "0" * 64])
        self.assertEqual(code, 2)
        self.assertIn("Dictionnaire refuse", erreur)
        self.assertNotIn("1. abc", sortie)

    def test_sha_malforme_code2(self):
        code, _, erreur = _executer(
            ["abc", "--dico", "{DICO}", "--dico-sha256", "xyz"])
        self.assertEqual(code, 2)
        self.assertIn("64 chiffres", erreur)

    def test_octets_invalides_filtres(self):
        mots = charger_dictionnaire_octets(b"abc\n\xff\xfe\nab\n", 2)
        self.assertEqual(mots, {"abc", "ab"})


class TestMoteurSha256(unittest.TestCase):
    def test_sans_certifie_code2(self):
        code, _, erreur = _executer(
            ["abc", "--dico", "{DICO}", "--moteur-sha256", "0" * 64])
        self.assertEqual(code, 2)
        self.assertIn("exige --certifie", erreur)

    def test_moteur_refuse_avant_execution(self):
        with tempfile.TemporaryDirectory() as dossier:
            faux = Path(dossier) / "moteur"
            faux.write_text("", encoding="utf-8")
            code, sortie, erreur = _executer(
                ["abc", "--dico", "{DICO}", "--certifie",
                 "--moteur", str(faux), "--moteur-sha256", "0" * 64])
        self.assertEqual(code, 2)
        self.assertIn("Moteur refuse", erreur)
        self.assertNotIn("certifiée", sortie)

    def test_sha_malforme_code2(self):
        code, _, erreur = _executer(
            ["abc", "--dico", "{DICO}", "--certifie",
             "--moteur-sha256", "court"])
        self.assertEqual(code, 2)
        self.assertIn("64 chiffres", erreur)

    @unittest.skipUnless(_moteur_reel() is not None, "binaire mots_verifie absent")
    def test_vrai_moteur_sha_correct(self):
        moteur = _moteur_reel()
        attendu = hashlib.sha256(moteur.read_bytes()).hexdigest()
        code, sortie, erreur = _executer(
            ["abc", "--dico", "{DICO}", "--certifie",
             "--moteur", str(moteur), "--moteur-sha256", attendu])
        self.assertEqual(code, 0, msg=erreur)
        self.assertIn("certifiée", sortie)


if __name__ == "__main__":
    unittest.main()
