# -*- coding: utf-8 -*-
"""Budget de régression du moteur certifié (Phase 5 du plan de
certification de bout en bout) : sur la clôture d'`amuserais` (66 mots,
dictionnaire archivé de l'exemple de référence), le moteur Lean doit
rendre la suite optimale de 18 mots en moins de 60 s. Test de budget,
pas une preuve de complexité — la borne prouvée reste la terminaison."""
import subprocess
import sys
import time
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CLOTURE = RACINE / "docs" / "exemple-plus-longue-suite" / "cloture_amuserais.txt"
SUITE_ATTENDUE = [
    "amuserais", "amuserai", "amusera", "amuser", "mauser", "maures",
    "amures", "mures", "muser", "muse", "mues", "meus", "emus", "eus",
    "sue", "use", "se", "es",
]


def _moteur_reel():
    nom = "mots_verifie.exe" if sys.platform.startswith("win") else "mots_verifie"
    candidat = RACINE / "lean" / ".lake" / "build" / "bin" / nom
    return candidat if candidat.is_file() else None


@unittest.skipUnless(_moteur_reel() is not None, "binaire mots_verifie absent")
class TestBudgetMoteur(unittest.TestCase):
    def test_amuserais_cloture(self):
        t0 = time.perf_counter()
        r = subprocess.run([str(_moteur_reel()), "amuserais",
                            "--dico", str(CLOTURE)],
                           capture_output=True, text=True, encoding="utf-8",
                           timeout=120)
        duree = time.perf_counter() - t0
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        for i, mot in enumerate(SUITE_ATTENDUE, start=1):
            self.assertIn(f"{i}. {mot}", r.stdout)
        self.assertLess(duree, 60.0,
                        msg=f"moteur trop lent sur clôture : {duree:.1f}s")


if __name__ == "__main__":
    unittest.main()
