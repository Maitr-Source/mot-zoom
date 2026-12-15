#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mots.py - transformer un mot en ne gardant que des mots francais qui ont un sens.

Deux operations sont autorisees, une seule a la fois :

  1. SUPPRIMER une lettre
     -> autorise seulement si le mot obtenu existe dans le dictionnaire ;

  2. INTERVERTIR deux lettres (echanger leurs places)
     -> autorise seulement si le mot obtenu existe dans le dictionnaire.

Le programme calcule la PLUS LONGUE suite de mots valides a partir du mot
donne.  Cette recherche est EXACTE : aucun budget, aucun plafond, aucun
resultat tronque.  (Voir plus bas le principe et la preuve de terminaison.)

Utilisation :
    python mots.py chien
    python mots.py chien --arbre          (affiche toutes les suites possibles)
    python mots.py chien --strict         (exige le mot de depart au dictionnaire)
    python mots.py chien --certifie       (moteur Lean prouve : delegue le calcul
                                           a mots_verifie, puis revérifie)
    python mots.py chien --min 3          (longueur minimale des mots)
    python mots.py chien --dico autre.txt --stats

Dictionnaire fourni : `mots_fr.txt`, construit a partir du lexique francais
Lexique 3.83 (lexique.org) :
  - entrées non capitalisées uniquement (pas de noms propres) ;
  - fréquence cumulée films + livres >= 0,1 occurrence par million ;
  - lettres a-z seulement, accents supprimés, longueur >= 2.
Les accents sont neutralisés ("élève" -> "eleve") : deux graphies qui ne
diffèrent que par les accents désignent le même mot.

----------------------------------------------------------------------------
PRINCIPE DE L'ALGORITHME EXACT
----------------------------------------------------------------------------
Une SUPPRESSION raccourcit strictement le mot : la longueur ne fait que
décroître, donc un mot déjà vu ne peut jamais réapparaître.

Une INTERVERSION conserve la longueur ET le multiensemble de lettres : on
reste donc dans la même classe d'anagrammes.  C'est le seul endroit où l'on
pourrait revenir sur un mot déjà visité.

Conséquence : l'état pertinent n'est pas « le mot » mais
    (mot courant, ensemble des mots déjà visités DANS SA CLASSE).
L'ensemble des mots visités aux longueurs supérieures est inutile : il est
inaccessible.  Cela rend la programmation dynamique EXACTE.

Terminaison : à chaque transition, le couple
    (longueur du mot, taille de la classe - nombre de mots visités)
décroît lexicographiquement (échange : la longueur est constante et le second
terme diminue ; suppression : la longueur diminue).  La récursion s'arrête.

Formalisation : cet algorithme à état réduit est formalisé en Lean 4
(`lean/Mots/DP.lean`, `bestDP`) et prouvé égal à la recherche exhaustive de
référence (`bestDP_eq_best`). La fidélité de ce fichier à `bestDP` est
établie par audit de code et tests différentiels exhaustifs sur le petit
domaine, pas par une preuve machine sur CPython (Niveau A ; voir
`docs/trust-boundary.md` et `docs/certification.md`).

Complexité : au plus  Σ  |C| · 2^|C|  états, où C parcourt les classes
d'anagrammes.  Avec le dictionnaire fourni, la plus grande classe fait 9
mots, soit au pire quelques centaines de milliers d'états.
"""

import re
import shutil
import subprocess
import sys
import argparse
import hashlib
import threading
import unicodedata
from pathlib import Path

LONGUEUR_MIN_DEFAUT = 2

# Garde-fou uniquement pour l'affichage exhaustif (--arbre) : le calcul de la
# meilleure suite, lui, n'est JAMAIS plafonné.
BUDGET_ARBRE = 200_000

# Garde-fous du chemin certifié (Phase 3 du plan de bout en bout) : le moteur
# Lean délégué (--certifie) est borné en temps et en volume de sortie, lus en
# continu. Tout dépassement tue le moteur et sort en code 3 (fail-safe).
DELAI_MOTEUR_DEFAUT = 600.0  # secondes, confortable pour D_2 complet
SORTIE_MOTEUR_MAX_DEFAUT = 10_000_000  # octets par flux (stdout, stderr)

# Sur Windows, quand la sortie est redirigée (fichier, pipe), Python encode en
# cp1252 et les accents peuvent casser.  On force l'UTF-8 dans ce cas ; dans
# un vrai terminal, le comportement par défaut est déjà correct.
if not sys.stdout.isatty():
    for _flux in (sys.stdout, sys.stderr):
        try:
            _flux.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass


def _sortir_entree_invalide(message):
    """Erreur d'entrée invalide : message sur stderr, code de sortie 2.

    Contrat d'interface figé (`docs/specification.md` § 10.10) :
    0 = succès (y compris « hors domaine » signalé), 2 = entrée invalide,
    3 = échec du contrôle interne d'admissibilité.
    """
    print(message, file=sys.stderr)
    sys.exit(2)


def _sortir_echec_interne(message):
    """Échec de contrôle interne : message sur stderr, code de sortie 3."""
    print(message, file=sys.stderr)
    sys.exit(3)


def _sha256_hex_attendu(valeur, option):
    """Valide (purement, avant tout accès fichier) un SHA-256 attendu :
    64 chiffres hexadécimaux. Retourne la forme minuscule, ou None."""
    if valeur is None:
        return None
    v = valeur.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", v):
        _sortir_entree_invalide(
            f"{option} attend un SHA-256 de 64 chiffres hexadecimaux.")
    return v


def _sha256_fichier(chemin):
    """SHA-256 d'un fichier, lu par blocs (le binaire moteur fait ~150 Mio)."""
    h = hashlib.sha256()
    with open(chemin, "rb") as fichier:
        for bloc in iter(lambda: fichier.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def _verifier_moteur_sha256(moteur, attendu):
    """Authentifie le binaire moteur avant exécution (Phase 3 du plan de
    certification de bout en bout) : si un SHA-256 est épinglé via
    `--moteur-sha256`, tout autre binaire est refusé (code 2, rien n'est
    exécuté ni certifié). Sans épinglage, comportement historique."""
    if attendu is None:
        return
    try:
        obtenu = _sha256_fichier(moteur)
    except OSError as erreur:
        _sortir_entree_invalide(
            f"Moteur certifie illisible : {moteur} "
            f"({erreur.strerror or erreur})")
    if obtenu != attendu:
        _sortir_entree_invalide(
            f"Moteur refuse : SHA-256 obtenu {obtenu}, attendu {attendu} "
            "(--moteur-sha256) ; aucun calcul certifie effectue.")


def _trouver_moteur(chemin_explicite):
    """Localise le binaire certifié `mots_verifie` (moteur Lean prouvé).

    Ordre : chemin explicite (`--moteur`), puis
    `lean/.lake/build/bin/mots_verifie[.exe]` à côté du script, puis le
    `PATH`. Un moteur introuvable est une erreur d'environnement signalée
    comme une entrée invalide (code 2) : sans moteur, rien ne peut être
    présenté comme certifié.
    """
    nom = "mots_verifie.exe" if sys.platform.startswith("win") else "mots_verifie"
    if chemin_explicite:
        p = Path(chemin_explicite).expanduser()
        if not p.is_file():
            _sortir_entree_invalide(
                f"Moteur certifie introuvable : {p} "
                "(construire avec : cd lean && lake build mots_verifie)")
        return p
    ici = Path(__file__).resolve().parent
    for candidat in (ici / "lean" / ".lake" / "build" / "bin" / nom, ici / nom):
        if candidat.is_file():
            return candidat
    trouve = shutil.which("mots_verifie")
    if trouve:
        return Path(trouve)
    _sortir_entree_invalide(
        "Moteur certifie introuvable : construire le binaire avec "
        "`cd lean && lake build mots_verifie`, ou indiquer son chemin "
        "avec --moteur.")


def _suite_depuis_sortie_moteur(sortie):
    """Extrait la suite des lignes numérotées («  3. cine ») de la sortie
    du moteur certifié, **strictement** : la numérotation doit commencer
    à 1 et progresser sans trou ni doublon, et chaque mot doit être en
    `a-z`. Toute autre forme donne une liste vide, traitée comme un
    échec (code 3) par l'appelant (parseur total, Phase 3 du plan)."""
    suite = []
    attendu = 1
    for ligne in sortie.splitlines():
        correspondance = re.match(r"\s*(\d+)\.\s+(\S+)\s*$", ligne)
        if not correspondance:
            continue
        if (int(correspondance.group(1)) != attendu
                or not re.fullmatch(r"[a-z]+", correspondance.group(2))):
            return []
        suite.append(correspondance.group(2))
        attendu += 1
    return suite


def _executer_moteur_certifie(moteur, mot, chemin_dico, longueur_min, strict,
                              delai=None, sortie_max=None):
    """Délègue le calcul au moteur certifié sur le dictionnaire complet
    (aucune clôture calculée en Python dans cette chaîne) et retourne la
    suite qu'il affiche. Tout échec du moteur — y compris dépassement du
    délai ou du plafond de sortie (Phase 3) — est un échec interne (code 3).
    """
    if delai is None:
        delai = DELAI_MOTEUR_DEFAUT
    if sortie_max is None:
        sortie_max = SORTIE_MOTEUR_MAX_DEFAUT
    commande = [str(moteur), mot, "--dico", str(chemin_dico),
                "--min", str(longueur_min)]
    if strict:
        commande.append("--strict")
    try:
        processus = subprocess.Popen(
            commande, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as erreur:
        _sortir_echec_interne(
            f"ERREUR : impossible d'executer le moteur certifie ({erreur}).")
    recus = {"stdout": [], "stderr": []}
    tailles = {"stdout": 0, "stderr": 0}
    depasse = []

    def _lire(flux, nom):
        try:
            while True:
                bloc = flux.read1(65536) if hasattr(flux, "read1") \
                    else flux.read(65536)
                if not bloc:
                    break
                recus[nom].append(bloc)
                tailles[nom] += len(bloc)
                if sortie_max is not None and tailles[nom] > sortie_max:
                    depasse.append(nom)
                    processus.kill()
                    break
        except (OSError, ValueError):
            pass

    lecteurs = [threading.Thread(target=_lire, args=(processus.stdout, "stdout"),
                                  daemon=True),
                threading.Thread(target=_lire, args=(processus.stderr, "stderr"),
                                  daemon=True)]
    for lecteur in lecteurs:
        lecteur.start()
    try:
        code = processus.wait(timeout=delai)
    except subprocess.TimeoutExpired:
        processus.kill()
        processus.wait()
        for lecteur in lecteurs:
            lecteur.join(timeout=5)
        _sortir_echec_interne(
            f"ERREUR : le moteur certifie a depasse le delai de "
            f"{delai:g} s (--moteur-timeout) ; aucun resultat certifie.")
    for lecteur in lecteurs:
        lecteur.join(timeout=5)
    if depasse:
        _sortir_echec_interne(
            f"ERREUR : la sortie du moteur certifie ({depasse[0]}) depasse "
            f"le plafond de {sortie_max} octets (--moteur-sortie-max) ; "
            "aucun resultat certifie.")
    sortie = b"".join(recus["stdout"]).decode("utf-8", errors="replace")
    erreur_moteur = b"".join(recus["stderr"]).decode("utf-8", errors="replace")
    if code != 0:
        _sortir_echec_interne(
            f"ERREUR : le moteur certifie a echoue (code {code}) : "
            f"{erreur_moteur.strip()}")
    suite = _suite_depuis_sortie_moteur(sortie)
    if not suite:
        _sortir_echec_interne(
            "ERREUR : aucune suite dans la sortie du moteur certifie.")
    return suite


def _executer_pile_geante(fonction, profondeur_estimee):
    """Exécute `fonction` dans un fil à grande pile, pour les chemins profonds.

    La profondeur de récursion de la recherche est bornée par la longueur du
    chemin, elle-même ≤ nombre de mots du dictionnaire + 1. Sur un dictionnaire
    forgé avec une longue chaîne, la limite par défaut de Python (1000) serait
    dépassée : on relève la limite (plafonnée à 20 000 frames — au-delà,
    `RecursionError`, échec bruyant plutôt que débordement de pile) et l'on
    exécute dans un fil dont la pile est aussi grande que le système le permet
    (essais décroissants de 128 Mio, les grandes valeurs étant refusées sur
    Windows). Toute exception de `fonction` est propagée à l'appelant.
    """
    ancienne = sys.getrecursionlimit()
    sys.setrecursionlimit(max(ancienne, min(profondeur_estimee + 1000, 20_000)))

    resultat = {}

    def piece():
        try:
            resultat["valeur"] = fonction()
        except BaseException as erreur:  # propagée telle quelle ci-dessous
            resultat["erreur"] = erreur

    for taille in (128, 64, 32):
        try:
            threading.stack_size(taille * 1024 * 1024)
            fil = threading.Thread(target=piece)
            fil.start()
        except (ValueError, RuntimeError, OverflowError):
            continue
        fil.join()
        break
    else:
        # Aucun fil à grande pile disponible : on restaure la limite d'origine
        # et l'on exécute directement (échec bruyant si trop profond).
        sys.setrecursionlimit(ancienne)
        return fonction()

    if "erreur" in resultat:
        raise resultat["erreur"]
    return resultat["valeur"]


# --------------------------------------------------------------------------
# Normalisation et dictionnaire
# --------------------------------------------------------------------------

def sans_accents(texte):
    """'Élève' -> 'eleve' (décomposition Unicode puis retrait des diacritiques)."""
    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn")


def normaliser(mot):
    """Minuscules, sans accents, sans espaces superflus."""
    return sans_accents(mot.strip().lower())


def trouver_dico(chemin):
    """Trouve le dictionnaire : --dico, puis un nom connu à côté du script."""
    if chemin:
        p = Path(chemin).expanduser()
        if not p.is_file():
            _sortir_entree_invalide(f"Dictionnaire introuvable : {p}")
        return p

    ici = Path(__file__).resolve().parent
    for nom in ("mots_fr.txt", "words.txt", "dico.txt"):
        for base in (ici, Path.cwd()):
            p = base / nom
            if p.is_file():
                return p

    _sortir_entree_invalide(
        "Aucun dictionnaire trouve.\n"
        "Mets un fichier 'mots_fr.txt' (un mot par ligne) a cote du script,\n"
        "ou indique-le : python mots.py chien --dico chemin/du/fichier.txt"
    )


def charger_dictionnaire_octets(contenu, longueur_min):
    """Charge les mots depuis des octets déjà lus en mémoire (une seule
    lecture : le SHA-256 éventuellement vérifié porte sur ces mêmes
    octets, sans fenêtre TOCTOU entre contrôle et parsing). Les octets
    indécodables en UTF-8 sont remplacés puis filtrés par le test `a-z`."""
    mots = set()
    for ligne in contenu.decode("utf-8", errors="replace").splitlines():
        mot = ligne.strip()
        if not mot:
            continue
        mot = normaliser(mot) if not mot.isascii() else mot.lower()
        if len(mot) >= longueur_min and mot.isascii() and mot.isalpha():
            mots.add(mot)
    return mots


def charger_dictionnaire(chemin, longueur_min):
    """Charge les mots (minuscules, sans accents, a-z) de longueur >= longueur_min.

    Toute erreur d'ouverture ou de lecture (fichier absent, permission
    refusée, répertoire, erreur disque) est une entrée invalide au sens du
    contrat §10.10 : message sur stderr et code de sortie 2, jamais de
    traceback non contrôlé.
    """
    try:
        contenu = Path(chemin).read_bytes()
    except OSError as erreur:
        _sortir_entree_invalide(
            f"Dictionnaire illisible : {chemin} ({erreur.strerror or erreur})")
    return charger_dictionnaire_octets(contenu, longueur_min)


def signature(mot):
    """Signature d'anagramme : les lettres triées ('chien' -> 'cehin')."""
    return "".join(sorted(mot))


def _est_transposition(a, b):
    """Vrai si b s'obtient en échangeant exactement deux positions de a."""
    if len(a) != len(b):
        return False
    i = j = -1
    for k in range(len(a)):
        if a[k] != b[k]:
            if i < 0:
                i = k
            elif j < 0:
                j = k
            else:
                return False          # plus de deux positions différentes
    return i >= 0 and j >= 0 and a[i] == b[j] and a[j] == b[i]


# --------------------------------------------------------------------------
# Le jeu
# --------------------------------------------------------------------------

class Jeu:
    def __init__(self, mots, longueur_min=LONGUEUR_MIN_DEFAUT):
        self.mots = frozenset(mots)
        self.longueur_min = longueur_min

        # Index des anagrammes : signature -> liste triée des mots de la classe.
        self._classes = {}
        for mot in self.mots:
            self._classes.setdefault(signature(mot), []).append(mot)
        for classe in self._classes.values():
            classe.sort()

        # Caches locaux (les voisinages d'un mot sont recalculés souvent).
        self._voisinages = {}
        self._memo = {}
        self.etats_examines = 0
        self.tronque = False

    # -- les deux opérations autorisées -----------------------------------

    def par_interversion(self, mot):
        """Mots du dictionnaire obtenus en échangeant deux positions de `mot`.

        On ne regarde que la classe d'anagrammes de `mot` : une interversion
        ne peut produire qu'un mot qui a les mêmes lettres.
        """
        resultat = []
        for autre in self._classes.get(signature(mot), ()):
            if (autre != mot
                    and len(autre) >= self.longueur_min
                    and _est_transposition(mot, autre)):
                resultat.append(autre)
        return resultat

    def par_suppression(self, mot):
        """Mots du dictionnaire obtenus en retirant exactement une lettre."""
        resultat = []
        for i in range(len(mot)):
            candidat = mot[:i] + mot[i + 1:]
            if (len(candidat) >= self.longueur_min
                    and candidat in self.mots
                    and candidat not in resultat):
                resultat.append(candidat)
        return resultat

    def successeurs(self, mot):
        """Tous les mots atteignables en UNE opération valide."""
        echanges, suppressions = self._voisinages_de(mot)
        return list(dict.fromkeys(echanges + suppressions))

    def _voisinages_de(self, mot):
        """(échanges, suppressions) mis en cache pour `mot`."""
        cache = self._voisinages.get(mot)
        if cache is None:
            cache = (tuple(self.par_interversion(mot)),
                     tuple(self.par_suppression(mot)))
            self._voisinages[mot] = cache
        return cache

    # -- recherche exacte de la plus longue suite -------------------------

    @staticmethod
    def _meilleure_de(a, b):
        """Vrai si la suite `a` est strictement préférée à `b`.

        Ordre total, indépendant du contexte (donc compatible avec la
        mémoïsation) :
          1. la plus longue ;
          2. à longueur égale, celle qui finit sur le mot le plus court ;
          3. puis la plus petite au sens lexicographique (déterminisme).
        """
        if len(a) != len(b):
            return len(a) > len(b)
        if len(a[-1]) != len(b[-1]):
            return len(a[-1]) < len(b[-1])
        return tuple(a) < tuple(b)

    def meilleure_suite(self, mot):
        """Plus longue suite de mots valides à partir de `mot` (exacte)."""
        self.etats_examines = 0
        return list(self._meilleure(mot, frozenset((mot,))))

    def _meilleure(self, mot, vus):
        cle = (mot, frozenset(vus))
        memorise = self._memo.get(cle)
        if memorise is not None:
            return memorise

        self.etats_examines += 1

        echanges, suppressions = self._voisinages_de(mot)
        meilleure = (mot,)

        # Échange : même longueur, on doit éviter les mots déjà vus.
        for suivant in echanges:
            if suivant in vus:
                continue
            candidat = (mot,) + self._meilleure(suivant, vus | {suivant})
            if self._meilleure_de(candidat, meilleure):
                meilleure = candidat

        # Suppression : la longueur diminue, la classe suivante est neuve.
        for suivant in suppressions:
            candidat = (mot,) + self._meilleure(suivant, frozenset((suivant,)))
            if self._meilleure_de(candidat, meilleure):
                meilleure = candidat

        self._memo[cle] = meilleure
        return meilleure

    # -- énumération exhaustive (option --arbre) --------------------------

    def toutes_les_suites(self, mot, plafond=50, budget=BUDGET_ARBRE):
        """Toutes les suites possibles, une opération à la fois.

        Peut être tronquée par `plafond` ou `budget` ; dans ce cas l'attribut
        `self.tronque` vaut True et l'appelant doit le signaler.
        """
        suites = []
        reste = [budget]
        self.tronque = False

        def explorer(courant, chemin):
            if reste[0] <= 0 or len(suites) >= plafond:
                self.tronque = True
                return
            reste[0] -= 1
            suivants = [v for v in self.successeurs(courant) if v not in chemin]
            if not suivants:
                suites.append(chemin)
                return
            for v in suivants:
                explorer(v, chemin + [v])
                if reste[0] <= 0 or len(suites) >= plafond:
                    self.tronque = True
                    return

        explorer(mot, [mot])
        return suites


# --------------------------------------------------------------------------
# Affichage
# --------------------------------------------------------------------------

def verifier_suite(jeu, suite, depart, exiger_depart=False):
    """Contrôle défensif d'admissibilité : ne doit jamais rien signaler.

    Renvoie la liste des problèmes détectés (vide = suite conforme).  Ce
    contrôle est exécuté à l'affichage : si l'algorithme était faux, on ne
    présenterait pas silencieusement une suite invalide comme valide.
    """
    problemes = []
    if not suite:
        return ["suite vide"]
    if suite[0] != depart:
        problemes.append("le premier mot n'est pas le mot de depart")
    if exiger_depart and depart not in jeu.mots:
        problemes.append("le mot de depart est absent du dictionnaire")
    vus = set()
    for i, mot in enumerate(suite):
        if i > 0 and mot not in jeu.mots:
            problemes.append(f"« {mot} » n'est pas au dictionnaire")
        if mot in vus:
            problemes.append(f"« {mot} » est repete")
        vus.add(mot)
        if i + 1 < len(suite) and suite[i + 1] not in jeu.successeurs(mot):
            problemes.append(f"transition illegale {mot} -> {suite[i + 1]}")
    return problemes


def decrire_etape(avant, apres):
    """Explique l'opération qui mène de `avant` à `apres`."""
    if len(apres) == len(avant) - 1:
        for i in range(len(avant)):
            if avant[:i] + avant[i + 1:] == apres:
                return f"on supprime « {avant[i]} » (lettre {i + 1})"
        return "on supprime une lettre"

    if len(apres) == len(avant):
        if apres == avant:
            return "operation inconnue"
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

    for suite in sorted(suites, key=lambda s: (-len(s), s)):
        marque = " *" if list(suite) == suite_optimale else ""
        print("  " + " > ".join(suite) + marque)

    if jeu.tronque:
        print()
        print("  ATTENTION : liste tronquee (plafond ou budget atteint),")
        print("  elle ne contient donc pas forcement toutes les suites.")
    else:
        print()
        print("  (liste complete)")


def main():
    parseur = argparse.ArgumentParser(
        description="Supprimer ou intervertir des lettres en gardant des mots valides.")
    parseur.add_argument("mot", nargs="?", help="mot de depart (ex. chien)")
    parseur.add_argument("--dico", help="fichier de mots (un mot par ligne)")
    parseur.add_argument("--min", type=int, default=LONGUEUR_MIN_DEFAUT,
                         help="longueur minimale d'un mot (defaut : 2)")
    parseur.add_argument("--strict", action="store_true",
                         help="refuser un mot de depart absent du dictionnaire")
    parseur.add_argument("--arbre", action="store_true",
                         help="afficher toutes les suites possibles")
    parseur.add_argument("--plafond", type=int, default=50,
                         help="nombre max de suites affichees avec --arbre")
    parseur.add_argument("--stats", action="store_true",
                         help="afficher des statistiques de recherche")
    parseur.add_argument("--certifie", action="store_true",
                         help="déléguer le calcul au moteur Lean certifié "
                              "(mots_verifie), puis revérifier son résultat")
    parseur.add_argument("--moteur",
                         help="chemin du binaire mots_verifie "
                              "(défaut : lean/.lake/build/bin/)")
    parseur.add_argument("--moteur-sha256",
                         help="SHA-256 attendu du binaire moteur "
                              "(--certifie) : tout autre binaire est "
                              "refusé avant exécution (code 2)")
    parseur.add_argument("--dico-sha256",
                         help="SHA-256 attendu du dictionnaire, calculé "
                              "sur les octets effectivement lus ; "
                              "divergence -> code 2")
    parseur.add_argument("--moteur-timeout", type=float, default=None,
                         help="délai maximal du moteur certifié, en secondes "
                              "(--certifie ; défaut : 600)")
    parseur.add_argument("--moteur-sortie-max", type=int, default=None,
                         help="plafond, en octets, de chaque flux du moteur "
                              "certifié (--certifie ; défaut : 10000000)")
    args = parseur.parse_args()

    if not args.mot:
        # Contrat §10.10 : un argument manquant est une entrée invalide (code 2),
        # pas un succès. L'aide reste affichée, sur stderr.
        parseur.print_help(sys.stderr)
        _sortir_entree_invalide(
            "Aucun mot de depart fourni. Exemple : python mots.py chien")

    if args.min < 1:
        _sortir_entree_invalide("--min doit etre un entier superieur ou egal a 1.")

    if args.plafond < 0:
        _sortir_entree_invalide("--plafond doit etre un entier superieur ou egal a 0.")

    if args.certifie and args.arbre:
        _sortir_entree_invalide(
            "--certifie et --arbre sont incompatibles : --arbre est un "
            "affichage énumératif non certifié.")

    if args.moteur_sha256 is not None and not args.certifie:
        _sortir_entree_invalide(
            "--moteur-sha256 exige --certifie : il authentifie le moteur "
            "avant délégation.")
    if not args.certifie and (args.moteur_timeout is not None
                              or args.moteur_sortie_max is not None):
        _sortir_entree_invalide(
            "--moteur-timeout/--moteur-sortie-max exigent --certifie : ils "
            "bornent l'exécution du moteur délégué.")
    if args.moteur_timeout is not None and args.moteur_timeout <= 0:
        _sortir_entree_invalide(
            "--moteur-timeout doit etre un nombre de secondes > 0.")
    if args.moteur_sortie_max is not None and args.moteur_sortie_max <= 0:
        _sortir_entree_invalide(
            "--moteur-sortie-max doit etre un nombre d'octets > 0.")
    # Validations pures des formes SHA-256 (avant tout accès fichier).
    sha_moteur_attendu = _sha256_hex_attendu(args.moteur_sha256, "--moteur-sha256")
    sha_dico_attendu = _sha256_hex_attendu(args.dico_sha256, "--dico-sha256")

    mot = normaliser(args.mot)
    if not mot:
        _sortir_entree_invalide("Mot vide.")
    if not (mot.isascii() and mot.isalpha()):
        _sortir_entree_invalide(f"« {args.mot} » n'est pas compose uniquement de lettres (a-z).")

    # Précedence figée (§10.10) : les validations sur les seuls arguments
    # (dont le hors-domaine, signalé avec le code 0) priment sur l'accès au
    # dictionnaire — aucun chargement n'est tenté dans ce cas.
    if len(mot) < args.min:
        print()
        print(f"Mot hors domaine : sa longueur ({len(mot)}) est inferieure")
        print(f"a la longueur minimale demandee ({args.min}).")
        return

    chemin_dico = trouver_dico(args.dico)
    if sha_dico_attendu is not None:
        # Lecture unique : le hash porte sur les octets effectivement
        # parsés ensuite (pas de fenêtre TOCTOU, Phase 4 du plan).
        try:
            contenu_dico = chemin_dico.read_bytes()
        except OSError as erreur:
            _sortir_entree_invalide(
                f"Dictionnaire illisible : {chemin_dico} "
                f"({erreur.strerror or erreur})")
        obtenu = hashlib.sha256(contenu_dico).hexdigest()
        if obtenu != sha_dico_attendu:
            _sortir_entree_invalide(
                f"Dictionnaire refuse : SHA-256 obtenu {obtenu}, "
                f"attendu {sha_dico_attendu} (--dico-sha256).")
        mots = charger_dictionnaire_octets(contenu_dico, args.min)
    else:
        mots = charger_dictionnaire(chemin_dico, args.min)
    if not mots:
        _sortir_entree_invalide(f"Le dictionnaire {chemin_dico} ne contient aucun mot exploitable.")

    jeu = Jeu(mots, longueur_min=args.min)

    print()
    print(f"Dictionnaire : {chemin_dico} ({len(mots)} mots)")
    print(f"Mot de depart : « {mot} » ({len(mot)} lettres)")

    if mot not in mots:
        if args.strict:
            _sortir_entree_invalide(f"« {mot} » est absent du dictionnaire (option --strict).")
        print(f"  (attention : « {mot} » n'est pas dans le dictionnaire,")
        print("   mais les mots obtenus devront, eux, y etre)")

    profondeur = len(mots) + 100
    meilleure = _executer_pile_geante(lambda: jeu.meilleure_suite(mot), profondeur)

    print()
    problemes = verifier_suite(jeu, meilleure, mot, exiger_depart=args.strict)
    if problemes:
        print("ERREUR INTERNE : la suite calculee n'est pas admissible :")
        for probleme in problemes:
            print(f"  - {probleme}")
        sys.exit(3)

    certifie = False
    if args.certifie:
        # Chemin certifié (option B, docs/architecture-correspondance.md) :
        # le moteur Lean prouvé calcule sur le dictionnaire complet ; son
        # résultat est revérifié ici et doit coïncider avec la DP Python.
        # Tout désaccord => échec bruyant (code 3), rien n'est certifié.
        moteur = _trouver_moteur(args.moteur)
        _verifier_moteur_sha256(moteur, sha_moteur_attendu)
        suite_certifiee = _executer_moteur_certifie(
            moteur, mot, chemin_dico, args.min, args.strict,
            delai=args.moteur_timeout, sortie_max=args.moteur_sortie_max)
        problemes_cert = verifier_suite(
            jeu, suite_certifiee, mot, exiger_depart=args.strict)
        if problemes_cert:
            _sortir_echec_interne(
                "ERREUR : la suite du moteur certifie n'est pas admissible : "
                + " ; ".join(problemes_cert))
        if suite_certifiee != meilleure:
            _sortir_echec_interne(
                "ERREUR : desaccord entre le moteur certifie et la DP Python "
                f"(moteur : {suite_certifiee} ; DP : {meilleure}).")
        certifie = True

    if len(meilleure) == 1:
        print("Aucune operation possible : ce mot est deja une impasse.")
    else:
        afficher_suite(meilleure)
        print()
        print(f"Resultat : {len(meilleure) - 1} operation(s), "
              f"de « {meilleure[0]} » a « {meilleure[-1]} » "
              f"({len(meilleure[-1])} lettre(s)).")
        if certifie:
            print("Suite optimale exacte certifiée : moteur Lean prouvé "
                  "(mots_verifie), revérifiée et identique à la DP Python.")
        else:
            print("Suite optimale exacte (aucun budget, aucun resultat tronque).")

    if args.stats:
        print(f"Etats examines : {jeu.etats_examines}")

    if args.arbre:
        _executer_pile_geante(
            lambda: afficher_arbre(jeu, mot, meilleure, plafond=args.plafond), profondeur)


if __name__ == "__main__":
    main()
