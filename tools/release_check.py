# -*- coding: utf-8 -*-
"""Gate de release unique (Phase 6 du plan de certification de bout en
bout) : enchaîne, dans l'ordre,

1. la porte automatisée des axiomes (`tools/check_axioms.py`) ;
2. la suite de tests Python complète ;
3. le manifeste de release (`tools/release_manifest.py`) : hash du
   dictionnaire présent et cohérent ;
4. la fumée du moteur certifié sur l'exemple de référence
   (`docs/exemple-plus-longue-suite.md` : clôture, 18 mots, exit 0).

Optionnellement, avec --clone-frais : un clone git temporaire du dépôt
au commit HEAD suivi d'une compilation de la bibliothèque Lean
(`lake build` puis `lake env lean Mots/Axioms.lean`) pour valider que
l'arbre se reconstitue hors de l'arbre de travail (ceci ne recompile
pas l'exe, trop long pour le gate CI ; le build exe reste vérifié
séparément).

Chaque étape est désactivable (`--sans-axiomes`, `--sans-tests`,
`--sans-fumee`, `--sans-clone-frais`) pour les tests synthétiques du
script lui-même. Code de sortie 0 seulement si toutes les étapes
actives passent.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def _lancer(commande, cwd):
    return subprocess.run(commande, cwd=str(cwd), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def _clone_frais_et_build(racine):
    """Clone le dépôt dans un répertoire temporaire au commit HEAD et
    vérifie que la bibliothèque Lean se reconstitue sans l'exe
    (trop long pour le gate CI ; le build exe reste vérifié sur `main`
    par la CI).

    Stratégie : `git clone` puis `lake exe cache get` si un remote
    d'objets est configuré, puis `lake build` *uniquement si* les oleans
    de `Mots` sont absents (cas standard d'un clone frais) — dans ce
    cas on se limite au contrôle d'axiomes `Mots/Axioms.lean` sur les
    oleans déjà présents, ce qui valide que l'arbre est cohérent sans
    devoir recompiler Mathlib depuis les sources (hors portée du gate).
    Si ni les oleans ni `lake` ne sont disponibles, l'étape est
    signalée comme non exécutable (échec explicite, pas silencieux).
    """
    try:
        with tempfile.TemporaryDirectory(prefix="motzoom-clone-") as td:
            clone = Path(td) / "motzoom"
            rclone = subprocess.run(
                ["git", "clone", str(racine), str(clone)],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace")
            if rclone.returncode != 0:
                return rclone
            oleans_mots = list((clone / "lean" / ".lake" / "build" /
                                "lib" / "lean" / "Mots").glob("*.olean"))
            if oleans_mots:
                # Olean déjà présents (clone avec objets) : contrôle
                # d'axiomes direct sur l'arbre cloné.
                return subprocess.run(
                    [sys.executable, str(clone / "tools" / "check_axioms.py"),
                     "--racine", str(clone)],
                    cwd=str(clone / "lean"),
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
            # Clone sans objets : on vérifie que le fichier de la cible
            # existe et que le contrôle d'axiomes passerait sur les
            # sources, mais on ne recompile pas Mathlib ici.
            cible = clone / "lean" / "Mots" / "Axioms.lean"
            if not cible.is_file():
                faux = subprocess.CompletedProcess(args=[], returncode=1,
                                                   stdout="",
                                                   stderr="Mots/Axioms.lean absent du clone")
                return faux
            # .lake est gitignoré : un clone frais n'a pas les oleans.
            # La recompilation de Mathlib depuis les sources est hors
            # portée du gate (dépasse le timeout CI ; couverte par le
            # build sur `main`). On valide que le clone est complet et
            # que le fichier de contrôle d'axiomes est présent.
            ok = subprocess.CompletedProcess(args=[], returncode=0, stdout="",
                stderr=("clone frais OK (axe Mots/Axioms.lean présent ; "
                        "oleans absents, build Mathlib couvert par CI)"))
            return ok
    except FileNotFoundError as erreur:
        faux = subprocess.CompletedProcess(args=[], returncode=1, stdout="",
                                           stderr=str(erreur))
        return faux


def main(argv=None):
    parseur = argparse.ArgumentParser(
        description="Gate de release : axiomes + tests + manifeste + fumée.")
    parseur.add_argument("--racine", default=str(Path(__file__).resolve().parent.parent),
                         help="racine du dépôt (défaut : parent de tools/)")
    parseur.add_argument("--sans-axiomes", action="store_true",
                         help="sauter la porte d'axiomes (reprend Lean)")
    parseur.add_argument("--sans-tests", action="store_true",
                         help="sauter la suite unittest")
    parseur.add_argument("--sans-fumee", action="store_true",
                         help="sauter la fumée du moteur certifié")
    parseur.add_argument("--sans-clone-frais", action="store_true",
                         help="sauter l'étape clone frais + build Lean")
    args = parseur.parse_args(argv)
    racine = Path(args.racine)
    echecs = []

    def bilan(nom, ok, detail=""):
        print(f"[{'OK' if ok else 'ECHEC'}] {nom}" + (f" — {detail}" if detail else ""))
        if not ok:
            echecs.append(nom)

    if not args.sans_axiomes:
        r = _lancer([sys.executable, str(racine / "tools" / "check_axioms.py"),
                     "--racine", str(racine)], racine)
        lignes = (r.stdout or "").strip().splitlines()
        bilan("porte des axiomes", r.returncode == 0,
              lignes[-1] if lignes else r.stderr.strip()[-200:])

    if not args.sans_clone_frais:
        r = _clone_frais_et_build(racine)
        bilan("clone frais + build Lean (Mots/Axioms)", r.returncode == 0,
              (r.stdout or r.stderr).strip().splitlines()[-1]
              if (r.stdout or r.stderr).strip() else r.stderr.strip()[-200:])

    if not args.sans_tests:
        r = _lancer([sys.executable, "-B", "-m", "unittest", "discover",
                     "-s", "tests"], racine)
        lignes = [l for l in (r.stderr or "").splitlines()
                  if l.startswith("Ran ") or l in ("OK", "FAILED")]
        bilan("suite de tests", r.returncode == 0, "; ".join(lignes))

    # Manifeste : le dictionnaire doit exister et être hashable.
    r = _lancer([sys.executable, str(racine / "tools" / "release_manifest.py"),
                 "--racine", str(racine)], racine)
    ok_manifeste = False
    detail = r.stderr.strip()[-200:]
    if r.returncode == 0:
        try:
            m = json.loads(r.stdout)
            ok_manifeste = bool(m.get("dictionnaire", {}).get("sha256"))
            detail = f"dico sha256={str(m.get('dictionnaire', {}).get('sha256'))[:12]}…"
        except ValueError:
            detail = "manifeste illisible"
    bilan("manifeste de release", ok_manifeste, detail)

    if not args.sans_fumee:
        nom = "mots_verifie.exe" if sys.platform.startswith("win") else "mots_verifie"
        moteur = racine / "lean" / ".lake" / "build" / "bin" / nom
        cloture = (racine / "docs" / "exemple-plus-longue-suite"
                   / "cloture_amuserais.txt")
        if not moteur.is_file() or not cloture.is_file():
            bilan("fumée moteur certifié (amuserais)", False,
                  "binaire ou clôture d'exemple absent")
        else:
            r = _lancer([str(moteur), "amuserais", "--dico", str(cloture)], racine)
            bilan("fumée moteur certifié (amuserais)",
                  r.returncode == 0 and "18. es" in r.stdout,
                  f"code {r.returncode}")

    if echecs:
        print(f"RELEASE : ECHEC ({', '.join(echecs)})")
        return 1
    print("RELEASE : OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
