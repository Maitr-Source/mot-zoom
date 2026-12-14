# Validation finale indépendante des preuves Lean — rapport

> Reproduction indépendante, sur clone Git frais au SHA exact, de la
> compilation et du contrôle d'axiomes des preuves Lean de mot-zoom,
> avec porte automatisée nouvelle. Exécutée le 2026-12-14.
> Sorties archivées : `docs/validation-finale-sorties/` (index dans
> son `README.md`). Ce rapport distingue strictement trois verdicts
> (§5) : compilation reproduite, axiomes contrôlés, implémentation
> Python — cette mission ne change rien à la troisième.

## 1. Arbre validé

- Prérequis (choix utilisateur) : push préalable du commit d'audit
  `46a394f` ; vérifié par l'API GitHub publique — `origin/main` =
  `441d55a02ebc49f838d7aec4938ae30fdc536890` au moment du clonage
  (enfant de `46a394f` ; ajout = seul fichier de plan
  `.kilo/plans/…`, arbre `lean/` inchangé).
- Clonage HTTPS dans un répertoire temporaire neuf hors OneDrive
  (`%TEMP%\kilo\validation-finale`), `checkout` du SHA exact,
  `git rev-parse HEAD` = `441d55a…` et arbre propre (à l'exception
  du répertoire de cache XDG créé par la validation elle-même,
  consigné dans `01-versions.txt`).

## 2. Versions utilisées

| Composant | Valeur relevée dans le clone |
|---|---|
| Lean | 4.36.0, commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9` |
| Lake | 5.0.0 (`5.0.0-src+611c117`) |
| Toolchain (`lean-toolchain`) | `leanprover/lean4:v4.36.0` |
| Mathlib (manifeste) | `fc4f59e577feb1a4956671bc04ac18aaaf8cd842` (v4.36.0) |
| Python (porte + tests) | 3.10.11 |
| Hôte | Windows (win32), x86_64 |

## 3. Commandes exécutées et résultats réels

Dans le clone, séquentiellement (`lean/` sauf mention contraire) :

1. `lake exe cache get` (cache XDG pointé sur un répertoire vierge
   du clone) : **exit 0** — 2246 fichiers Mathlib réellement
   téléchargés depuis `cache.mathlib.org`, 5078 décompressés d'une
   première passe interrompue par un disque plein (incident §4).
2. `lake build` : trois premiers essais en échec (lecture `.olean`)
   puis amorçage modulaire (`Mots.Order`, `Mots.Verify`, `Mots.DP`,
   `Mots.Reference`, `Mots.Spec` — chacun finalement vert) et
   **build complet réussi, 18 266 jobs** (`08-build-complet-final.txt`).
3. `lake build mots_verifie` : **réussi** (`09-build-exe.txt`, log
   complet ; la ligne d'axiomes du lemme-pont y figure).
4. `lake env lean Mots/Axioms.lean` : **exit 0, 53 lignes**,
   sortie **identique** à l'archive de l'audit
   (`docs/audit-axiomes-sortie.txt`), comparaison mécanique effectuée.
5. `lake env lean --run Mots/Reference.lean` : 3 exemples exécutés.
6. Fumée : exécutable frais du clone sur `clotures/chien.txt`,
   suite optimale, exit 0.
7. Porte automatisée (`tools/check_axioms.py`, §4) : **exit 0** sur
   le clone (rejeu sur la sortie capturée en 4) et **exit 0** sur le
   dépôt local (Lean exécuté en direct).

## 4. Porte automatisée des axiomes (nouveau)

`tools/check_axioms.py` remplace le bloc `grep` de la CI : il dérive
la liste attendue des `#print axioms` de l'arbre ciblé, exécute (ou
relit) la sortie Lean, et échoue si un théorème attendu ou critique
est absent/dupliqué, si un ensemble d'axiomes déborde de
{`propext`, `Classical.choice`, `Quot.sound`}, si `sorryAx` ou
`ofReduceBool` apparaît, ou si Lean sort en erreur. Tests unitaires
synthétiques : `tests/test_check_axioms.py` (8 cas, dont les négatifs
`sorryAx`, `ofReduceBool`, axiome inconnu, théorème manquant).
Intégration : l'étape « Contrôle des axiomes » du job Lean de
`.github/workflows/certification.yml` appelle désormais ce script
(YAML revalidé). Premier passage réel : un bug d'encodage du script
(`⊆` sous console cp1252) a fait échouer la porte *après* analyse
verte sur les deux arbres — corrigé (reconfiguration UTF-8), cas
consigné ici et couvert indirectement par les tests (revue du code).

## 5. Verdicts (à ne pas confondre)

**(a) Compilation reproduite.** Sur clone Git frais au SHA
`441d55a…`, `lake build` (18 266 jobs) et l'exécutable se construisent
depuis le cache Mathlib épinglé, après les relances transitoires du
§6. — *Ceci atteste la reproductibilité du build, pas la correction
des preuves.*

**(b) Axiomes contrôlés.** Les 53 théorèmes listés ne dépendent que
des axiomes usuels (ou de sous-ensembles) ; les 7 critiques —
`optimal`, `best_dominates`, `bestDP_optimal`, `bestDP_dominates`,
`bestDP_eq_best`, `optimal_spec`, `optimal_spec_sigma` — portent
chacun exactement `[propext, Classical.choice, Quot.sound]`
(transitivement, par `#print axioms`). La porte automatisée échouera
désormais si cette situation change. — *Ceci atteste l'absence de
`sorryAx`/axiomes exotiques dans les preuves contrôlées, pas que le
binaire exécuté les implémente (couche I/O testée, cf. dossier).*

**(c) Implémentation Python.** Inchangée par cette mission : toujours
Niveau A (auditée/testée, correspondance DP prouvée au niveau du
modèle, exécution CPython non prouvée). Aucune phrase de ce rapport ne
doit être lue comme certifiant `mots.py`.

**Dépendances déclaratives transitives** (relevé méta du clone,
`15-dependances.txt` ; intersection `Mots.*`, hors le théorème
lui-même) : `optimal` 27, `best_dominates` 30, `bestDP_optimal` 29,
`bestDP_dominates` 35, `bestDP_eq_best` 33, `optimal_spec` 27,
`optimal_spec_sigma` 33 constantes internes — cohérent avec les
chaînes de preuve lues pendant l'audit (`bestDP_eq_best` = union des
deux optimalités). Ce relevé est mécanique (BFS `Expr.getUsedConstants`)
mais ne remplace pas la lecture des preuves pour la justesse des
lemmes intermédiaires.

## 6. Anomalies rencontrées

1. **Disque plein** pendant la première passe de cache (l'ancien
   clone d'audit occupait l'espace) : `No space left on device` ;
   résolu par suppression de l'ancien clone (8,1 Go libérés), passe
   reprise — les logs `03-build-essai*.txt` consignent la reprise.
2. **Lectures `.olean` transitoirement refusées** sous build
   parallèle (7 essais au total sur des modules tournants, fichiers
   de taille identique au dépôt : pas de corruption) ; convergence
   par amorçage modulaire puis build complet. Même classe d'incident
   qu'aux audits précédents (antivirus/verrous Windows).
3. **Encodage de la porte** (§4) : premier passage en échec sur
   l'affichage, analyse déjà verte — bug du script, corrigé.
4. **Cache Mathlib** : téléchargement effectif de 2246 fichiers
   grâce au cache XDG vierge ; 5078 fichiers provenaient de la passe
   interrompue du point 1. La reconstruction depuis les sources
   n'a pas été exécutée (décision assumée, `docs/tcb.md` §2.3).
5. Aucune anomalie mathématique : aucun `sorryAx`, aucun axiome
   non autorisé, aucune sortie d'axiomes divergente entre clone,
   dépôt et archive.

## 7. Limites

Un seul hôte physique (Windows) : « machine propre » = clone frais +
`.lake` vierge + toolchain épinglée, pas une VM — énoncé pour éviter
toute sur-interprétation. Le run CI n°3 (porte intégrée, arbre
postérieur) reste à observer après push ; localement, la porte et
toute la chaîne ont été exécutées sur les deux arbres.
