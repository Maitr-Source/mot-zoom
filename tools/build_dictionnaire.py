#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reconstruit `mots_fr.txt` à partir de Lexique 3.83.

Source : https://www.lexique.org/databases/Lexique383/Lexique383.tsv
(TSV, 25 850 780 octets, encodage UTF-8), épinglée par SHA-256
(`SHA256_SOURCE_EPINGLE`, vérifié par reconstruction bit-identique de
`mots_fr.txt` le 2026-12-15 ; Phase 4 du plan de bout en bout).

Règles (décision D5 de `docs/specification.md`) :

  * entrées **non capitalisées** uniquement (les noms propres capitalisés de
    la source sont exclus) ;
  * fréquence cumulée films + livres >= `--seuil` (0,1 par million par défaut) ;
  * accents supprimés (NFD), caractères `a-z` uniquement ;
  * longueur >= `--min` (2 par défaut), doublons fusionnés.

Exemple :

    python tools/build_dictionnaire.py --source Lexique383.tsv
    python tools/build_dictionnaire.py --telecharger
"""

import argparse
import hashlib
import sys
import unicodedata
import urllib.request
from pathlib import Path

URL = "https://www.lexique.org/databases/Lexique383/Lexique383.tsv"

# SHA-256 du TSV Lexique383.tsv téléchargé le 2026-12-15 (25 850 780 octets).
# La reconstruction depuis cette source redonne exactement le SHA-256 de
# `mots_fr.txt` (910e5e38…b77beb, 85 574 mots) : provenance épinglée.
SHA256_SOURCE_EPINGLE = \
    "637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b"


def sha256_fichier(chemin):
    """SHA-256 d'un fichier, lu par blocs."""
    empreinte = hashlib.sha256()
    with open(chemin, "rb") as fichier:
        for bloc in iter(lambda: fichier.read(1 << 20), b""):
            empreinte.update(bloc)
    return empreinte.hexdigest()


def sans_accents(texte):
    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn")


def construire(chemin_source, seuil, longueur_min):
    meilleure = {}  # mot normalisé -> meilleure fréquence vue
    with open(chemin_source, encoding="utf-8") as fichier:
        entete = fichier.readline().rstrip("\n").split("\t")
        index = {nom: i for i, nom in enumerate(entete)}
        colonnes = ("ortho", "cgram", "freqfilms2", "freqlivres")
        for nom in colonnes:
            if nom not in index:
                sys.exit(f"Colonne absente de {chemin_source} : {nom}")

        for ligne in fichier:
            champs = ligne.rstrip("\n").split("\t")
            if len(champs) < len(entete):
                continue

            ortho = champs[index["ortho"]].strip()
            # Un nom propre capitalisé n'est pas un mot du jeu.
            if not ortho or ortho != ortho.lower():
                continue

            mot = sans_accents(ortho)
            if not (mot.isascii() and mot.isalpha() and len(mot) >= longueur_min):
                continue

            try:
                frequence = (float(champs[index["freqfilms2"]] or 0)
                             + float(champs[index["freqlivres"]] or 0))
            except ValueError:
                frequence = 0.0

            if frequence > meilleure.get(mot, -1.0):
                meilleure[mot] = frequence

    return sorted(mot for mot, freq in meilleure.items() if freq >= seuil)


def main():
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError):
            pass
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parseur.add_argument("--source", default="Lexique383.tsv",
                         help="fichier Lexique383.tsv (défaut : ./Lexique383.tsv)")
    parseur.add_argument("--sortie", default="mots_fr.txt",
                         help="fichier de sortie (défaut : ./mots_fr.txt)")
    parseur.add_argument("--seuil", type=float, default=0.1,
                         help="fréquence cumulée minimale par million (défaut : 0,1)")
    parseur.add_argument("--min", type=int, default=2,
                         help="longueur minimale d'un mot (défaut : 2)")
    parseur.add_argument("--telecharger", action="store_true",
                         help="télécharge Lexique383.tsv dans --source s'il est absent")
    parseur.add_argument("--sha256", default=None,
                         help="SHA-256 attendu de la source (défaut : valeur "
                              "épinglée SHA256_SOURCE_EPINGLE ; 'aucune' "
                              "désactive le contrôle)")
    args = parseur.parse_args()

    if args.min < 1 or args.seuil < 0:
        sys.exit("--min doit être >= 1 et --seuil doit être >= 0.")

    source = Path(args.source)
    if not source.is_file():
        if not args.telecharger:
            sys.exit(f"Source introuvable : {source}\n"
                     "Télécharge-la avec --telecharger ou indique --source.")
        print(f"Téléchargement de {URL} -> {source} ...")
        urllib.request.urlretrieve(URL, source)

    if args.sha256 == "aucune":
        attendu = None
    elif args.sha256 is not None:
        attendu = args.sha256.lower()
    else:
        attendu = SHA256_SOURCE_EPINGLE
    if attendu is not None:
        if len(attendu) != 64 or any(
                c not in "0123456789abcdef" for c in attendu):
            sys.exit(f"--sha256 doit être 'aucune' ou 64 chiffres "
                     f"hexadécimaux : {args.sha256!r}")
        obtenu = sha256_fichier(source)
        if obtenu != attendu:
            sys.exit(f"Source refusée : SHA-256 obtenu {obtenu}, attendu "
                     f"{attendu} (--sha256) ; reconstruction abandonnée.")

    mots = construire(source, args.seuil, args.min)
    sortie = Path(args.sortie)
    sortie.write_text("\n".join(mots) + "\n", encoding="utf-8", newline="\n")

    print(f"Ecrit : {sortie}")
    print(f"Mots   : {len(mots)}")
    print(f"Seuil  : {args.seuil} / million ; longueur minimale : {args.min}")


if __name__ == "__main__":
    main()
