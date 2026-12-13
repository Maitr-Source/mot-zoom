#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mots.py - transformer un mot en ne gardant que des mots qui ont un sens.

Deux operations sont autorisees, et une seule a la fois :

  1. SUPPRIMER une lettre
     -> autorise seulement si le mot obtenu existe dans le dictionnaire

  2. INTERVERTIR deux lettres (echanger leurs places)
     -> autorise seulement si le mot obtenu existe dans le dictionnaire

Le script cherche la plus longue suite de mots valides a partir du mot
donne, puis l'affiche etape par etape.

Utilisation :
    python mots.py chien
    python mots.py chien --arbre        (affiche toutes les suites possibles)
    python mots.py chien --dico mon_dico.txt --min 2

Dictionnaire : fichier texte, un mot par ligne (mots_fr.txt par defaut).
Les accents sont ignores ("eleve" pour "élève") afin que tout reste simple.

Le fichier mots_fr.txt fourni est la fusion de deux listes libres :
  - github.com/Taknok/French-Wordlist        (francais.txt)
  - github.com/clem9669/wordlists            (dictionnaire_fr_small)
soit 43 690 mots de 2 lettres et plus, sans accents.
"""

import sys
import unicodedata
import argparse
from pathlib import Path

# Nombre maximum de mots explores par la recherche exhaustive (--arbre)
# pour eviter de partir en vrille sur les mots tres longs.
BUDGET_ARBRE = 200000


# Sur Windows, quand la sortie est redirigee (fichier, pipe), Python encode en
# cp1252 et les accents / guillemets francais peuvent casser. On force l'UTF-8
# dans ce cas seulement ; dans un vrai terminal, le comportement par defaut est
# deja correct.
if not sys.stdout.isatty():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass


# --------------------------------------------------------------------------
# Utilitaires
# --------------------------------------------------------------------------

def sans_accents(texte):
    """Renvoie le texte en minuscules et sans accents : 'Élève' -> 'eleve'."""
    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose
                   if unicodedata.category(c) != "Mn")


def normaliser(mot):
    return sans_accents(mot.strip().lower())


def trouver_dico(chemin):
    """Trouve le fichier de dictionnaire : --dico, puis a cote du script."""
    if chemin:
        p = Path(chemin).expanduser()
        if not p.is_file():
            sys.exit(f"Dictionnaire introuvable : {p}")
        return p

    ici = Path(__file__).resolve().parent
    for nom in ("mots_fr.txt", "words.txt", "dico.txt"):
        for base in (ici, Path.cwd()):
            p = base / nom
            if p.is_file():
                return p

    sys.exit(
        "Aucun dictionnaire trouve.\n"
        "Mets un fichier 'mots_fr.txt' (un mot par ligne) a cote du script,\n"
        "ou indique-le : python mots.py chien --dico chemin/du/fichier.txt"
    )


def charger_dictionnaire(chemin, longueur_min):
    """Charge les mots (minuscules, sans accents) de longueur >= longueur_min."""
    mots = set()
    with open(chemin, encoding="utf-8", errors="replace") as fichier:
        for ligne in fichier:
            mot = normaliser(ligne)
            # On ne garde que les mots faits uniquement de a-z.
            if len(mot) >= longueur_min and mot.isascii() and mot.isalpha():
                mots.add(mot)
    return mots


# --------------------------------------------------------------------------
# Le jeu
# --------------------------------------------------------------------------

class Jeu:
    def __init__(self, mots, longueur_min=2):
        self.mots = mots
        self.longueur_min = longueur_min
        self._memo = {}      # mot -> meilleure suite depuis ce mot
        self._visites = 0    # compteur de mots analyses (pour les stats)

    # -- les deux operations autorisees -----------------------------------

    def par_interversion(self, mot):
        """Mots valides obtenus en echangeant deux lettres de place."""
        resultat, vus = [], set()
        lettres = list(mot)
        for i in range(len(mot)):
            for j in range(i + 1, len(mot)):
                if lettres[i] == lettres[j]:
                    continue          # echanger deux lettres identiques = rien
                lettres[i], lettres[j] = lettres[j], lettres[i]
                candidat = "".join(lettres)
                lettres[i], lettres[j] = lettres[j], lettres[i]
                if candidat != mot and candidat in self.mots and candidat not in vus:
                    vus.add(candidat)
                    resultat.append(candidat)
        return resultat

    def par_suppression(self, mot):
        """Mots valides obtenus en retirant une seule lettre."""
        resultat = []
        for i in range(len(mot)):
            candidat = mot[:i] + mot[i + 1:]
            if (len(candidat) >= self.longueur_min
                    and candidat in self.mots
                    and candidat not in resultat):
                resultat.append(candidat)
        return resultat

    def successeurs(self, mot):
        """Tous les mots atteignables en UNE operation valide."""
        return self.par_interversion(mot) + self.par_suppression(mot)

    # -- recherche de la plus longue suite --------------------------------

    def _chemins_interversion(self, mot, budget=20000):
        """Tous les mots atteignables depuis `mot` par echanges successifs,
        avec, pour chacun, un long chemin d'echanges valide.

        Intervertir des lettres ne change pas les lettres du mot : on reste
        donc toujours entre anagrammes. Cette famille est toute petite (souvent
        2-3 mots), d'ou la recherche exhaustive ci-dessous.
        """
        chemins = {mot: [mot]}
        reste = [budget]

        def explorer(courant, chemin):
            if reste[0] <= 0:
                return
            for voisin in self.par_interversion(courant):
                if voisin in chemin:          # pas de retour en arriere
                    continue
                nouveau = chemin + [voisin]
                if len(nouveau) > len(chemins.get(voisin) or []):
                    chemins[voisin] = nouveau
                    reste[0] -= 1
                    explorer(voisin, nouveau)

        explorer(mot, [mot])
        return chemins

    def _cle(self, suite):
        """Critere de comparaison : suite la plus longue, puis mot final court."""
        return (len(suite), -len(suite[-1]), tuple(suite))

    def meilleure_suite(self, mot):
        """Plus longue suite de mots valides a partir de `mot`."""
        if mot in self._memo:
            return self._memo[mot]

        self._visites += 1
        meilleure = [mot]

        # Une interversion garde la longueur : on explore d'abord toute la
        # famille d'anagrammes, puis on supprime une lettre depuis n'importe
        # lequel de ces anagrammes.
        for atteint, chemin in self._chemins_interversion(mot).items():
            # Une suite peut tres bien s'arreter sur un simple echange.
            if self._cle(chemin) > self._cle(meilleure):
                meilleure = chemin
            for suivant in self.par_suppression(atteint):
                if suivant in chemin:       # securite anti-boucle
                    continue
                candidat = chemin + self.meilleure_suite(suivant)
                if self._cle(candidat) > self._cle(meilleure):
                    meilleure = candidat

        self._memo[mot] = meilleure
        return meilleure

    # -- recherche exhaustive (option --arbre) ----------------------------

    def toutes_les_suites(self, mot, plafond=50):
        """Toutes les suites possibles (une operation a la fois), plafonnees."""
        suites = []
        budget = [BUDGET_ARBRE]

        def explorer(courant, chemin):
            if budget[0] <= 0 or len(suites) >= plafond:
                return
            budget[0] -= 1
            suivants = [v for v in self.successeurs(courant) if v not in chemin]
            if not suivants:
                suites.append(chemin)
                return
            for v in suivants:
                explorer(v, chemin + [v])
                if budget[0] <= 0 or len(suites) >= plafond:
                    return

        explorer(mot, [mot])
        return suites


# --------------------------------------------------------------------------
# Affichage
# --------------------------------------------------------------------------

def decrire_etape(avant, apres):
    """Explique l'operation qui mene de `avant` a `apres`."""
    if len(apres) == len(avant) - 1:
        for i in range(len(avant)):
            if avant[:i] + avant[i + 1:] == apres:
                return f"on supprime « {avant[i]} » (lettre {i + 1})"
        return "on supprime une lettre"

    if len(apres) == len(avant):
        i = next(k for k in range(len(avant)) if avant[k] != apres[k])
        for j in range(len(avant)):
            if j != i and avant[j] == apres[i] and avant[i] == apres[j]:
                return (f"on echange « {avant[i]} » et « {avant[j]} » "
                        f"(lettres {i + 1} et {j + 1})")
        return "on intervertit deux lettres"

    return "operation inconnue"


def afficher_suite(suite):
    print(f"  1. {suite[0]}")
    for numero, (avant, apres) in enumerate(zip(suite, suite[1:]), start=2):
        print(f"  {numero}. {apres:<14} <- {decrire_etape(avant, apres)}")


def afficher_arbre(jeu, mot, suite_optimale, plafond=50):
    suites = jeu.toutes_les_suites(mot, plafond=plafond)
    print()
    print(f"Toutes les suites possibles (limite : {plafond}) :")
    print()

    # On marque la suite optimale d'une etoile.
    for suite in sorted(suites, key=lambda s: (-len(s), s)):
        marque = " *" if suite == suite_optimale else ""
        print("  " + " > ".join(suite) + marque)

    if len(suites) >= plafond:
        print()
        print("  (liste tronquee : relance avec --plafond pour en voir plus)")


def main():
    parseur = argparse.ArgumentParser(
        description="Supprimer ou intervertir des lettres en gardant des mots valides.")
    parseur.add_argument("mot", nargs="?", help="mot de depart (ex. chien)")
    parseur.add_argument("--dico", help="fichier de mots (un mot par ligne)")
    parseur.add_argument("--min", type=int, default=2,
                         help="longueur minimale d'un mot (defaut : 2)")
    parseur.add_argument("--arbre", action="store_true",
                         help="afficher toutes les suites possibles")
    parseur.add_argument("--plafond", type=int, default=50,
                         help="nombre max de suites affichees avec --arbre")
    args = parseur.parse_args()

    if not args.mot:
        parseur.print_help()
        print()
        print("Exemple : python mots.py chien")
        return

    mot = normaliser(args.mot)
    if not mot:
        sys.exit("Mot vide.")

    chemin_dico = trouver_dico(args.dico)
    mots = charger_dictionnaire(chemin_dico, args.min)
    if not mots:
        sys.exit(f"Le dictionnaire {chemin_dico} ne contient aucun mot exploitable.")

    jeu = Jeu(mots, longueur_min=args.min)

    print()
    print(f"Dictionnaire : {chemin_dico} ({len(mots)} mots)")
    print(f"Mot de depart : « {mot} » ({len(mot)} lettres)")

    if mot not in mots:
        print(f"  (attention : « {mot} » n'est pas dans le dictionnaire,")
        print("   mais les mots obtenus devront, eux, y etre)")

    if len(mot) <= args.min:
        print()
        print("Mot trop court : aucune suppression possible.")
        return

    meilleure = jeu.meilleure_suite(mot)

    print()
    if len(meilleure) == 1:
        print("Aucune operation possible : ce mot est deja une impasse.")
        return

    afficher_suite(meilleure)

    print()
    print(f"Resultat : {len(meilleure) - 1} operation(s), "
          f"de « {meilleure[0]} » a « {meilleure[-1]} » "
          f"({len(meilleure[-1])} lettre(s)).")
    print(f"({jeu._visites} mots analyses)")

    if args.arbre:
        afficher_arbre(jeu, mot, meilleure, plafond=args.plafond)


if __name__ == "__main__":
    main()
