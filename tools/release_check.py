# -*- coding: utf-8 -*-
"""Gate de release unique (Phase 6 du plan de certification de bout en
bout) : enchaîne, dans l'ordre,

1. la porte automatisée des axiomes (`tools/check_axioms.py`) ;
2. la suite de tests Python complète ;
3. le manifeste de release (`tools/release_manifest.py`) : hash du
   dictionnaire présent et cohérent ;
4. la fumée du moteur certifié sur l'exemple de référence
   (`docs/exemple-plus-longue-suite.md` : clôture, 18 mots, exit 0).

Chaque étape est désactivable (`--sans-axiomes`, `--sans-tests`,
`--sans-fumee`) pour les tests synthétiques du script lui-même.
Code de sortie 0 seulement si toutes les étapes actives passent.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def _lancer(commande, cwd):
    return subprocess.run(commande, cwd=str(cwd), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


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
