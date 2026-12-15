# -*- coding: utf-8 -*-
"""Tests des bornes d'exécution du moteur certifié (Phase 3 du plan de
certification de bout en bout) : `--moteur-timeout`, `--moteur-sortie-max`.
Tout dépassement du délai ou du plafond de sortie tue le moteur et sort
en code 3 (fail-safe : aucun résultat certifié)."""
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

import mots  # noqa: E402

PETIT_DICO = "abc\nab\nba\nbc\n"


def _executer(argv):
    with tempfile.TemporaryDirectory() as dossier:
        dico = Path(dossier) / "dico.txt"
        dico.write_text(PETIT_DICO, encoding="utf-8")
        rel = [a.replace("{DICO}", str(dico)) for a in argv]
        r = subprocess.run([sys.executable, str(RACINE / "mots.py"), *rel],
                           capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout, r.stderr


def _moteur_reel():
    nom = "mots_verifie.exe" if sys.platform.startswith("win") else "moteur_verifie"
    candidat = RACINE / "lean" / ".lake" / "build" / "bin" / nom
    return candidat if candidat.is_file() else None


class _FauxProcessus:
    """Popen simulé : flux en mémoire, code de retour fixe ou expiration."""

    def __init__(self, stdout=b"", stderr=b"", code=0, expire=False):
        self.stdout = io.BytesIO(stdout)
        self.stderr = io.BytesIO(stderr)
        self._code = code
        self._expire = expire
        self.tue = False
        self._attentes = 0

    def wait(self, timeout=None):
        self._attentes += 1
        if self._expire and self._attentes == 1:
            raise subprocess.TimeoutExpired(cmd="faux-moteur", timeout=timeout)
        return self._code

    def kill(self):
        self.tue = True


def _executer_avec_faux(faux, **bornes):
    with tempfile.TemporaryDirectory() as dossier:
        dico = Path(dossier) / "dico.txt"
        dico.write_text(PETIT_DICO, encoding="utf-8")
        with mock.patch.object(mots.subprocess, "Popen",
                               lambda *a, **k: faux):
            return mots._executer_moteur_certifie(
                "faux-moteur", "abc", dico, 2, False, **bornes)


class TestBornesMoteur(unittest.TestCase):
    def test_timeout_code3_et_moteur_tue(self):
        faux = _FauxProcessus(expire=True)
        with self.assertRaises(SystemExit) as ctx:
            _executer_avec_faux(faux, delai=0.1)
        self.assertEqual(ctx.exception.code, 3)
        self.assertTrue(faux.tue)

    def test_plafond_sortie_code3(self):
        faux = _FauxProcessus(stdout=b"x" * 10000)
        with self.assertRaises(SystemExit) as ctx:
            _executer_avec_faux(faux, delai=10, sortie_max=1024)
        self.assertEqual(ctx.exception.code, 3)
        self.assertTrue(faux.tue)

    def test_plafond_stderr_code3(self):
        faux = _FauxProcessus(stderr=b"y" * 10000)
        with self.assertRaises(SystemExit) as ctx:
            _executer_avec_faux(faux, delai=10, sortie_max=1024)
        self.assertEqual(ctx.exception.code, 3)

    def test_sans_certifie_code2(self):
        for option, valeur in (("--moteur-timeout", "5"),
                               ("--moteur-sortie-max", "1000")):
            code, _, erreur = _executer(
                ["abc", "--dico", "{DICO}", option, valeur])
            self.assertEqual(code, 2, msg=option)
            self.assertIn("exigent --certifie", erreur)

    def test_valeurs_non_positives_code2(self):
        for option, valeur in (("--moteur-timeout", "0"),
                               ("--moteur-timeout", "-1"),
                               ("--moteur-sortie-max", "0")):
            code, _, erreur = _executer(
                ["abc", "--dico", "{DICO}", "--certifie",
                 option, valeur])
            self.assertEqual(code, 2, msg=f"{option} {valeur}")
            self.assertIn("> 0", erreur)

    @unittest.skipUnless(_moteur_reel() is not None, "binaire mots_verifie absent")
    def test_vrai_moteur_bornes_genereuses(self):
        code, sortie, erreur = _executer(
            ["abc", "--dico", "{DICO}", "--certifie",
             "--moteur-timeout", "120", "--moteur-sortie-max", "1000000"])
        self.assertEqual(code, 0, msg=erreur)
        self.assertIn("certifiée", sortie)


if __name__ == "__main__":
    unittest.main()
