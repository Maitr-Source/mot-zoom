# -*- coding: utf-8 -*-
"""Tests de l'épinglage de provenance de D_2 (Phase 4 du plan de bout en
bout) : `tools/build_dictionnaire.py` vérifie le SHA-256 de la source
Lexique avant reconstruction (défaut : valeur épinglée
`SHA256_SOURCE_EPINGLE`, dont la reconstruction de `mots_fr.txt` réel a
été vérifiée bit-identique le 2026-12-15)."""
import hashlib
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SCRIPT = RACINE / "tools" / "build_dictionnaire.py"

SOURCE = (
    "ortho\tcgram\tfreqfilms2\tfreqlivres\n"
    "abc\tNOM\t1.5\t2.5\n"
    "abc\tVER\t0.1\t0.1\n"
    "Chien\tNOM\t9\t9\n"
    "école\tNOM\t1\t1\n"
    "ab\tNOM\t0.02\t0.03\n"
)


def _charger_script():
    spec = importlib.util.spec_from_file_location("build_dictionnaire", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _reconstruire(extra):
    """Lance le script de reconstruction sur une petite source factice."""
    with tempfile.TemporaryDirectory() as dossier:
        dossier = Path(dossier)
        source = dossier / "Lexique383.tsv"
        source.write_text(SOURCE, encoding="utf-8", newline="\n")
        sortie = dossier / "dico.txt"
        r = subprocess.run(
            [sys.executable, str(SCRIPT), "--source", str(source),
             "--sortie", str(sortie), *extra],
            capture_output=True, text=True, encoding="utf-8")
        contenu = sortie.read_text(encoding="utf-8") if sortie.exists() else None
        return r, contenu


class TestEpinglageSource(unittest.TestCase):
    def test_constante_epinglee(self):
        module = _charger_script()
        self.assertEqual(
            module.SHA256_SOURCE_EPINGLE,
            "637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b")

    def test_sha256_correct_reconstruit(self):
        attendu = hashlib.sha256(SOURCE.encode("utf-8")).hexdigest()
        r, contenu = _reconstruire(["--sha256", attendu])
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        self.assertEqual(contenu, "abc\necole\n")

    def test_sha256_incorrect_refuse(self):
        r, contenu = _reconstruire(["--sha256", "0" * 64])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Source refusee", r.stderr.replace("é", "e"))
        self.assertIsNone(contenu)

    def test_defaut_epingle_refuse_source_factice(self):
        # Sans --sha256, la valeur épinglée s'applique : toute autre
        # source (ici factice) est refusée avant reconstruction.
        r, contenu = _reconstruire([])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("637ba37a", r.stderr)
        self.assertIsNone(contenu)

    def test_sha256_aucune_desactive(self):
        r, contenu = _reconstruire(["--sha256", "aucune"])
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        self.assertEqual(contenu, "abc\necole\n")

    def test_sha256_malforme_rejete(self):
        r, contenu = _reconstruire(["--sha256", "xyz"])
        self.assertNotEqual(r.returncode, 0)
        self.assertIsNone(contenu)


if __name__ == "__main__":
    unittest.main()
