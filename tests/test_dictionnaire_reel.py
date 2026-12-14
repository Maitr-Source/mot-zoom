# -*- coding: utf-8 -*-
"""Intégrité du dictionnaire réel `mots_fr.txt` (Phase 5).

Le contenu linguistique du dictionnaire n'est pas certifiable (choix
éditorial depuis Lexique 3.83, voir `docs/trust-boundary.md`), mais son
**intégrité** oui : hash SHA-256 épinglé, format figé (un mot par ligne,
`a-z` uniquement, triés, uniques, longueur >= 2). Toute dérive silencieuse
du fichier échoue ici. La reconstruction depuis la source est assurée par
`tools/build_dictionnaire.py` (source non épinglée par hash : voir le
dossier de certification).
"""
from __future__ import annotations

import hashlib
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DICO_REEL = RACINE / "mots_fr.txt"
SHA256_ATTENDU = "910e5e381b81ea272286a0c7c9101e48dcfa85190ac1ff308397f00231b77beb"


@unittest.skipUnless(DICO_REEL.is_file(), "mots_fr.txt absent")
class TestDictionnaireReel(unittest.TestCase):
    def test_hash_epingle(self):
        empreinte = hashlib.sha256(DICO_REEL.read_bytes()).hexdigest()
        self.assertEqual(empreinte, SHA256_ATTENDU)

    def test_format_fige(self):
        lignes = DICO_REEL.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lignes), 85574)
        self.assertTrue(all(ligne.isascii() and ligne.isalpha()
                            and ligne.islower() for ligne in lignes))
        self.assertTrue(all(len(ligne) >= 2 for ligne in lignes))
        self.assertEqual(lignes, sorted(lignes))
        self.assertEqual(len(lignes), len(set(lignes)))


if __name__ == "__main__":
    unittest.main()
