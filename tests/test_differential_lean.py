# -*- coding: utf-8 -*-
"""Différentiel génératif Python ↔ moteur Lean natif (Phase 7).

Sur des petits dictionnaires aléatoires reproductibles (graine fixe),
la suite affichée par `mots_verifie` (moteur prouvé) doit être
**identique** à celle de la DP Python (`Jeu`) et à celle de l'oracle
exhaustif indépendant. Ce test complète `tools/compare_lean.py`
(mots fixes du vrai dictionnaire, hors suite unitaire) par une
génération systématique dans la suite `unittest` — sans valeur de
preuve : un échantillon, pas une équivalence démontrée.

Sauté si le binaire `mots_verifie` n'est pas construit.
"""
from __future__ import annotations

import random
import re
import subprocess
import sys
import tempfile
import unittest
from itertools import product
from pathlib import Path

from mots import Jeu
from tests.reference_oracle import optimum

RACINE = Path(__file__).resolve().parent.parent
NOM_EXE = "mots_verifie.exe" if sys.platform.startswith("win") else "mots_verifie"
EXECUTABLE = RACINE / "lean" / ".lake" / "build" / "bin" / NOM_EXE


def _suite_depuis_sortie(sortie):
    suite = []
    for ligne in sortie.splitlines():
        m = re.match(r"\s*\d+\.\s+(\S+)\s*$", ligne)
        if m:
            suite.append(m.group(1))
    return suite


@unittest.skipUnless(EXECUTABLE.is_file(), "binaire mots_verifie absent (lake build mots_verifie)")
class TestDifferentielGeneratif(unittest.TestCase):
    def test_petits_dictionnaires_aleatoires_seedes(self):
        rng = random.Random(12345)
        univers = ["".join(p) for n in (2, 3, 4) for p in product("abcd", repeat=n)]
        for cas in range(24):
            dico = sorted(rng.sample(univers, rng.randint(1, 14)))
            depart = rng.choice(univers)
            longueur_min = rng.choice([1, 2])
            with self.subTest(cas=cas, dico=dico, depart=depart, m=longueur_min):
                with tempfile.TemporaryDirectory() as dossier:
                    chemin = Path(dossier) / "dico.txt"
                    chemin.write_text("\n".join(dico) + "\n", encoding="utf-8")
                    resultat = subprocess.run(
                        [str(EXECUTABLE), depart, "--dico", str(chemin),
                         "--min", str(longueur_min)],
                        capture_output=True, text=True, encoding="utf-8", timeout=60,
                    )
                self.assertEqual(resultat.returncode, 0, msg=resultat.stderr)
                suite_moteur = _suite_depuis_sortie(resultat.stdout)
                suite_python = Jeu(set(dico), longueur_min=longueur_min).meilleure_suite(depart)
                suite_oracle = optimum(dico, depart, longueur_min)
                self.assertEqual(suite_moteur, suite_python)
                self.assertEqual(suite_moteur, suite_oracle)


if __name__ == "__main__":
    unittest.main()
