# -*- coding: utf-8 -*-
"""Tests de la porte automatisée des axiomes (`tools/check_axioms.py`).

Sorties synthétiques uniquement (aucun appel à Lean) : chaque cas
interdit doit produire au moins une violation, les cas licites aucune.
"""
import unittest

from tools.check_axioms import THEOREMES_CRITIQUES, analyser

CRIT = THEOREMES_CRITIQUES
ATTENDUS = CRIT + ["Mots.verifier_sound"]


def ligne(nom, axiomes="propext, Classical.choice, Quot.sound"):
    return f"'{nom}' depends on axioms: [{axiomes}]"


def sortie_nominale():
    lignes = [ligne(n) for n in ATTENDUS]
    lignes[0] = ligne(CRIT[0], "propext, Quot.sound")  # sous-ensemble licite
    lignes[1] = f"'{CRIT[1]}' does not depend on any axioms"
    return "\n".join(lignes) + "\n"


class TestPorteAxiomes(unittest.TestCase):
    def test_cas_nominal(self):
        self.assertEqual(analyser(sortie_nominale(), ATTENDUS, 0), [])

    def test_code_lean_non_nul(self):
        self.assertTrue(analyser(sortie_nominale(), ATTENDUS, 1))

    def test_sorry_ax(self):
        v = analyser(sortie_nominale() + ligne("Mots.X", "sorryAx") + "\n", ATTENDUS, 0)
        self.assertTrue(any("sorryAx" in x for x in v))

    def test_of_reduce_bool(self):
        texte = sortie_nominale().replace("propext, Classical.choice, Quot.sound",
                                          "Lean.ofReduceBool")
        v = analyser(texte, ATTENDUS, 0)
        self.assertTrue(any("ofReduceBool" in x for x in v))

    def test_axiome_inconnu(self):
        texte = sortie_nominale() + ligne("Mots.X", "MonAxiomePerso") + "\n"
        v = analyser(texte, ATTENDUS, 0)
        self.assertTrue(any("MonAxiomePerso" in x for x in v))

    def test_theoreme_attendu_manquant(self):
        lignes = [l for l in sortie_nominale().splitlines() if "verifier_sound" not in l]
        v = analyser("\n".join(lignes) + "\n", ATTENDUS, 0)
        self.assertTrue(any("verifier_sound" in x for x in v))

    def test_theoreme_critique_manquant(self):
        lignes = [l for l in sortie_nominale().splitlines() if CRIT[0] not in l]
        v = analyser("\n".join(lignes) + "\n", ATTENDUS, 0)
        self.assertTrue(any("critique" in x and CRIT[0] in x for x in v))

    def test_doublon(self):
        v = analyser(sortie_nominale() + ligne(ATTENDUS[0]) + "\n", ATTENDUS, 0)
        self.assertTrue(any("double" in x for x in v))


if __name__ == "__main__":
    unittest.main()
