# -*- coding: utf-8 -*-
"""Porte automatisée des axiomes (validation finale des preuves).

Exécute `lake env lean Mots/Axioms.lean` dans l'arbre ciblé (ou lit une
sortie pré-capturée avec --sortie) et échoue (code 1) si l'une des
conditions suivantes est violée :

- le code de sortie de Lean n'est pas 0 ;
- un théorème listé par `#print axioms` dans `lean/Mots/Axioms.lean`
  est absent de la sortie, ou présent en double ;
- un théorème critique (liste ci-dessous) est absent ;
- un ensemble d'axiomes n'est pas inclus dans
  {propext, Classical.choice, Quot.sound} (les sous-ensembles et
  « does not depend on any axioms » sont acceptés) ;
- `sorryAx` ou `ofReduceBool` apparaît quelque part dans la sortie.

Les attendus sont dérivés de l'arbre ciblé (`--racine`), de sorte que
le même script juge un arbre à 33 contrôles comme un arbre à 53.
La porte ne prouve rien sur l'implémentation Python : elle contrôle
uniquement les dépendances axiomatiques des théorèmes Lean listés.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

AXIOMES_AUTORISES = {"propext", "Classical.choice", "Quot.sound"}

THEOREMES_CRITIQUES = [
    "Mots.optimal",
    "Mots.best_dominates",
    "Mots.bestDP_optimal",
    "Mots.bestDP_dominates",
    "Mots.bestDP_eq_best",
    "Mots.optimal_spec",
    "Mots.optimal_spec_sigma",
]

RE_ATTENDU = re.compile(r"^#print axioms\s+(\S+)\s*$", re.MULTILINE)
RE_DEPEND = re.compile(r"^'(.+?)' depends on axioms: \[(.*)\]\s*$", re.MULTILINE)
RE_AUCUN = re.compile(r"^'(.+?)' does not depend on any axioms\s*$", re.MULTILINE)


def attendus_depuis_arbre(racine: Path) -> list:
    texte = (racine / "lean" / "Mots" / "Axioms.lean").read_text(encoding="utf-8")
    return RE_ATTENDU.findall(texte)


def analyser(sortie: str, attendus: list, code_lean: int) -> list:
    """Retourne la liste des violations (vide = porte verte)."""
    violations = []
    if code_lean != 0:
        violations.append(f"code de sortie Lean != 0 : {code_lean}")
    if "sorryAx" in sortie:
        violations.append("sorryAx présent dans la sortie")
    if "ofReduceBool" in sortie:
        violations.append("ofReduceBool présent dans la sortie")

    trouves = {}
    for nom, corps in RE_DEPEND.findall(sortie):
        axiomes = {a.strip() for a in corps.split(",") if a.strip()}
        if nom in trouves:
            violations.append(f"théorème en double dans la sortie : {nom}")
        trouves[nom] = axiomes
    for nom in RE_AUCUN.findall(sortie):
        if nom in trouves:
            violations.append(f"théorème en double dans la sortie : {nom}")
        trouves[nom] = set()

    for nom in attendus:
        if nom not in trouves:
            violations.append(f"théorème attendu absent de la sortie : {nom}")
    for nom in THEOREMES_CRITIQUES:
        if nom not in trouves:
            violations.append(f"théorème critique absent de la sortie : {nom}")
    for nom, axiomes in trouves.items():
        interdits = axiomes - AXIOMES_AUTORISES
        if interdits:
            violations.append(
                f"axiomes non autorisés pour {nom} : {sorted(interdits)}")
    return violations


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--racine", default=str(Path(__file__).resolve().parent.parent),
                           help="racine de l'arbre à contrôler (défaut : parent de tools/)")
    analyseur.add_argument("--sortie", default=None,
                           help="fichier de sortie pré-capturée (sinon exécution Lean)")
    options = analyseur.parse_args(argv)
    racine = Path(options.racine)

    attendus = attendus_depuis_arbre(racine)
    if options.sortie:
        sortie = Path(options.sortie).read_text(encoding="utf-8")
        code_lean = 0
    else:
        resultat = subprocess.run(
            ["lake", "env", "lean", "Mots/Axioms.lean"],
            cwd=str(racine / "lean"), capture_output=True, text=True,
            encoding="utf-8", errors="replace")
        sortie = (resultat.stdout or "") + (resultat.stderr or "")
        code_lean = resultat.returncode
    print(sortie, end="" if sortie.endswith("\n") or not sortie else "\n")

    violations = analyser(sortie, attendus, code_lean)
    for nom in attendus:
        print(f"contrôle : {nom}")
    if violations:
        print("\nPORTE DES AXIOMES : ÉCHEC", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        return 1
    print(f"\nPORTE DES AXIOMES : OK ({len(attendus)} théorèmes contrôlés, "
          f"axiomes inclus dans {sorted(AXIOMES_AUTORISES)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
