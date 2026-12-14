# Phase 6 — Vérification des interfaces et frontières de confiance

> Chaîne d'exécution auditée des deux CLI (`mots.py` et `mots_verifie`),
> maillon par maillon. Pour chaque maillon : **formalisation** quand elle
> est raisonnablement possible, sinon **contrat figé + tests**.
> Les divergences trouvées ont été corrigées (Phase 6.2) et verrouillées
> par des tests (§5). Contrat de codes : spécification §10.10.

## 1. Chaîne Python (`mots.py`)

| Maillon | Comportement (contrat) | Statut |
|---|---|---|
| Arguments | `argparse` : mot positionnel requis (absent → aide stderr + **2**, Phase 2) ; `--min`/`--plafond` entiers ; `--help` → 0 (convention) | testé CLI |
| Validations pures (ordre figé Phase 6) | `--min < 1` → 2 ; `--plafond < 0` → 2 ; `--certifie`+`--arbre` → 2 ; mot vide/hors `a-z` après `ν` → 2 ; **hors domaine → 0 signalé, avant tout accès fichier** | testé CLI (dont précedence) |
| Résolution du dictionnaire | `--dico` explicite (existant, fichier) sinon `mots_fr.txt`/`words.txt`/`dico.txt` (script puis cwd) ; absent → 2 | testé CLI |
| Chargement | `charger_dictionnaire` : erreurs d'E/S → 2 (Phase 2, `except OSError`) ; filtrage `ν`+`a-z`+longueur, doublons fusionnés ; dictionnaire vide après filtrage → 2 | testé (+ contrat Lean `parseDict`) |
| Calcul DP | `Jeu.meilleure_suite` (mémoïsation) sur pile géante plafonnée (20 000 frames) ; échec bruyant au-delà | testé (chaîne 1 099) ; algorithme prouvé via `bestDP` |
| Contrôle interne | `verifier_suite` avant tout affichage ; échec → **3**, aucune suite présentée | testé |
| Mode `--certifie` | délégation à `mots_verifie` sur dictionnaire complet ; revérification + égalité DP exigées ; moteur absent → 2, tout désaccord → 3 | testé (Phase 4) |
| Affichage | UTF-8 forcé si non-tty ; `--arbre` borné avec troncature signalée | testé CLI |
| Encodage/récupération | flux réécrits en UTF-8 (`mots.py:80`) ; `BrokenPipeError` en cas de consommateur fermé (ex. `\| head`) → traceback Python (code 1 du shell) : **limite documentée**, hors contrat 0/2/3 (environnement console Windows visé ; aucun faux résultat n'est présenté) | documenté, non testé |

## 2. Chaîne Lean (`mots_verifie`, `lean/Main.lean`)

| Maillon | Comportement (contrat) | Statut |
|---|---|---|
| Arguments | `parseArgs` : `--dico`/`--min` sans valeur ou suivis d'un drapeau → erreur usage **2** ; `--min` non entier → 2 ; second positionnel → 2 ; `--strict` | testé CLI (nouveau `tests/test_lean_cli.py`) |
| Validations pures (ordre figé Phase 6) | mot absent → usage **2** ; `--min < 1` → 2 ; hors `a-z` → 2 ; **hors domaine → 0 avant chargement** (avant : chargement d'abord — défaut corrigé) | testé CLI |
| Chargement | `loadDict` : lecture, `trimAscii`, exclusion vide/hors `a-z` ; erreur d'E/S → « Dictionnaire illisible » **2** | testé CLI ; contrat `parseDict` |
| Prédicat d'acceptation | `isSigmaWord` (chaînes) **prouvé égal** au prédicat formalisé `Mots.isSigmaWordB` (`isSigmaWord_eq_isSigmaWordB`, `Main.lean`) ↔ `SigmaWord` (`isSigmaWordB_eq_true`) | **prouvé** (compilation) |
| Moteur | `Mots.best` au carburant canonique | **prouvé** (`optimal`, `optimal_spec`, `optimal_spec_sigma`) |
| Contrôle interne | `verifier` avant affichage ; échec → **3** | **prouvé** (`verifier_sound`) |
| Affichage | lignes numérotées «  N. mot » (format parsé par `--certifie`) | testé CLI |
| Écriture stdout fermée | `IO.println` en échec → exception runtime Lean non interceptée : même limite documentée que Python (§1), aucun faux résultat | documenté |

## 3. Divergences relevées et corrigées en Phase 6

1. **`mots_verifie` sans argument** chargeait d'abord le dictionnaire par
   défaut (~12 min pour le dictionnaire complet) avant de répondre.
   → mot absent : usage + code 2 immédiats.
2. **Hors domaine après chargement** dans les deux CLI : un dictionnaire
   manquant masquait le signalement hors domaine et l'inverse coûtait un
   chargement complet. → précedence figée : validations pures
   (dont hors domaine, code 0) **avant** tout accès fichier, dans les deux
   CLI (spécification §10.10 complétée). Conséquence assumée :
   `ab --min 3 --dico inexistant` → 0 hors domaine (avant : 2).
3. **`mots_verifie --dico --min 2`** consommait `--min` comme nom de
   fichier (message confus). → garde : valeur commençant par `--` = valeur
   manquante, erreur claire (code 2). `argparse` faisait déjà cela côté Python.
4. **Chargeurs divergents sur la casse** (documentée, inchangée) : le
   chargeur Python normalise (`ÉLÈVE`→`eleve` inclus) ; le chargeur Lean
   exclut toute ligne hors `a-z` (majuscules exclues). En mode `--certifie`,
   une divergence de ce type entre DP et moteur produit un désaccord →
   code 3 fail-safe, jamais un faux « certifié ».

## 4. Frontière de confiance d'interface (résumé)

Prouvé : prédicat `a-z` de `Main` = prédicat formalisé ; moteur ;
`verifier`. Contractuel + testé : parsing des arguments des deux CLI,
ordre des validations, codes de sortie, chargement/erreurs d'E/S,
sérialisation affichée (format numéroté), délégation `--certifie`.
Non couvert (documenté) : flux stdout fermés en cours d'écriture
consommateur ; sémantique exacte des signaux hors Windows/console ;
versions d'interpréteur au-delà de celles épinglées (3.10.11 / 3.12).

## 5. Tests ajoutés (Phase 6)

- `tests/test_lean_cli.py` (nouveau, 12 tests, sauté si binaire absent) :
  nominal, argument manquant, précedence hors-domaine-avant-chargement,
  dictionnaire illisible, `--dico` sans valeur / suivi d'un drapeau,
  `--min 0` / non entier, mot hors alphabet, argument inattendu, `--strict`.
- `tests/test_cli.py` (+4) : précedence hors-domaine Python, `--min`
  non entier, `--dico` sans valeur, mot avec espace interne.
- Suite complète : **147 tests OK** ; `compare_lean.py` inchangé.
