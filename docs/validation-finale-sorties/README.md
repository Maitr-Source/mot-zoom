# Sorties archivées — validation finale indépendante des preuves Lean

Chaque fichier est la capture UTF-8 d'une commande réellement exécutée
dans le clone frais (SHA `441d55a02ebc49f838d7aec4938ae30fdc536890`,
%TEMP%\kilo\validation-finale), sauf mention contraire. Rapport :
`docs/validation-finale-preuves.md`.

| Fichier | Commande / contenu |
|---|---|
| `01-versions.txt` | `git rev-parse HEAD`, `git status`, versions Lean/Lake/Python, toolchain, révision Mathlib du manifeste |
| `02-cache-get.txt` | `lake exe cache get` (clone) — 2246 fichiers téléchargés, cache XDG vierge |
| `03-build-essai{1,2,3}.txt` | 3 premiers `lake build` du clone : échecs transitoires de lecture `.olean` (détaillés), aucun changement de source |
| `03b-Mots.Order-essai1.txt`, `03b-Mots.Verify-essai1.txt` | amorçage modulaire convergent |
| `03-build-complet-essai1.txt` | build complet : échec transitoire résiduel (Mots.DP/Reference) |
| `08-build-complet-final.txt` | `lake build` complet réussi (18 266 jobs) |
| `09-build-exe.txt` | `lake build mots_verifie` réussi (log complet) |
| `10-axiomes-raw.txt` | `lake env lean Mots/Axioms.lean` dans le clone — 53 lignes, identique à `docs/audit-axiomes-sortie.txt` |
| `11-reference.txt` | `lake env lean --run Mots/Reference.lean` — 3 exemples |
| `12-fumee-exe.txt` | exécutable frais du clone sur `clotures/chien.txt` (code 0) |
| `13-porte-clone.txt` | `python tools/check_axioms.py --racine <clone> --sortie 10-axiomes-raw.txt` — exit 0 |
| `14-porte-local.txt` | `python tools/check_axioms.py --racine <dépôt local>` (Lean exécuté en direct) — exit 0 |
| `15-dependances.txt` | relevé méta des dépendances déclaratives transitives (intersection `Mots.*`) des 7 théorèmes critiques, fichier temporaire du clone |
