# -*- coding: utf-8 -*-
"""Tests du manifeste de release (`tools/release_manifest.py`) et de la
gate de release (`tools/release_check.py`, étapes légères uniquement)."""
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tools.release_check import main as release_main
from tools.release_manifest import manifeste

RACINE = Path(__file__).resolve().parent.parent


def _arbre_factice(base):
    (base / "mots_fr.txt").write_bytes(b"abc\nab\n")
    lean = base / "lean"
    lean.mkdir()
    (lean / "lean-toolchain").write_text("leanprover/lean4:v4.36.0\n",
                                         encoding="utf-8")
    (lean / "lake-manifest.json").write_text(
        json.dumps({"packages": [{"name": "mathlib", "rev": "deadbeef"}]}),
        encoding="utf-8")
    moteur = base / "moteur.bin"
    moteur.write_bytes(b"faux-binaire")
    return moteur


class TestManifeste(unittest.TestCase):
    def test_hashes_et_epingles(self):
        with tempfile.TemporaryDirectory() as dossier:
            base = Path(dossier)
            moteur = _arbre_factice(base)
            m = manifeste(base, moteur)
            self.assertEqual(m["dictionnaire"]["sha256"],
                             hashlib.sha256(b"abc\nab\n").hexdigest())
            self.assertEqual(m["moteur"]["sha256"],
                             hashlib.sha256(b"faux-binaire").hexdigest())
            self.assertEqual(m["toolchain"], "leanprover/lean4:v4.36.0")
            self.assertEqual(m["mathlib_rev"], "deadbeef")

    def test_dictionnaire_absent(self):
        with tempfile.TemporaryDirectory() as dossier:
            m = manifeste(Path(dossier))
            self.assertIsNone(m["dictionnaire"]["sha256"])
            self.assertIsNone(m["moteur"])


class TestReleaseCheckLeger(unittest.TestCase):
    def test_gate_sans_etapes_lourdes_sur_dépot_reel(self):
        tampon = io.StringIO()
        with redirect_stdout(tampon):
            code = release_main(["--racine", str(RACINE), "--sans-axiomes",
                                 "--sans-tests", "--sans-fumee"])
        self.assertEqual(code, 0, msg=tampon.getvalue())
        self.assertIn("manifeste de release", tampon.getvalue())

    def test_gate_echoue_sans_dictionnaire(self):
        with tempfile.TemporaryDirectory() as dossier:
            tampon = io.StringIO()
            with redirect_stdout(tampon):
                code = release_main(["--racine", dossier, "--sans-axiomes",
                                     "--sans-tests", "--sans-fumee"])
            self.assertNotEqual(code, 0)

    def test_clone_frais_sur_depot_reel(self):
        # Clone frais du dépôt réel : le contrôle d'axiomes passe sur
        # l'arbre cloné (les oleans du dépôt sont présents, y compris
        # dans les cas où le git ignore .lake — cette assertion porte
        # sur le mécanisme de clone, pas sur une recompilation).
        tampon = io.StringIO()
        with redirect_stdout(tampon):
            code = release_main(["--racine", str(RACINE),
                                 "--sans-axiomes", "--sans-tests",
                                 "--sans-fumee"])
        self.assertEqual(code, 0, msg=tampon.getvalue())
        self.assertIn("clone frais + build Lean", tampon.getvalue())


if __name__ == "__main__":
    unittest.main()
