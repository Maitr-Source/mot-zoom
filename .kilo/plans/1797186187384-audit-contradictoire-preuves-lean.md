# Plan — Validation finale indépendante des preuves Lean

## Contexte et faits établis (vérifiés dans le dépôt, 2026-12-14)

- **Aucun contrôle automatisé des axiomes n'existe.** La CI se contente d'un
  `grep` (`certification.yml`, job lean) : échec si `sorryAx`, présence de
  3 noms. Faiblesses réelles : `Lean.ofReduceBool` passerait inaperçu (seul
  `sorryAx` est greppé), l'absence d'un théorème parmi les 50 autres n'est
  pas détectée, aucun ensemble d'axiomes par théorème n'est vérifié.
- **Deux arbres coexistent :** GitHub `origin/main` = `4bf41c7` (Phase 10,
  `Axioms.lean` à 33 contrôles) ; arbre local = `46a394f` (audit des
  preuves, 53 contrôles + lemme-pont dans `Main.lean`), **non poussé**
  (push SSH bloqué en session d'audit — `publickey`). Décision utilisateur :
  pousser d'abord, puis cloner ce SHA exact.
- **Précédent à ne pas confondre :** l'audit des preuves a déjà reconstruit
  une *copie* fraîche (`docs/audit-mathematique-preuves.md` §5) — copie ≠
  clonage, cache local réutilisé, échecs transitoires de lecture `.olean`
  sous build parallèle. Cette mission refait la validation au standard
  supérieur : clonage Git réel + porte automatisée.
- **Théorèmes critiques nommés par la mission :** `Mots.optimal`,
  `Mots.best_dominates`, `Mots.bestDP_optimal`, `Mots.bestDP_dominates`,
  `Mots.bestDP_eq_best`, `Mots.optimal_spec`, `Mots.optimal_spec_sigma`.
- **Discipline de verdict (mission) :** compilation réussie ≠ contrôle
  d'axiomes ≠ certification de l'implémentation Python. Trois affirmations
  séparées, jamais fusionnées. Aucune réécriture de preuve sans nécessité
  démontrée.

## Tâches ordonnées

### 0. Prérequis — push du SHA à valider (utilisateur)
L'utilisateur pousse `46a394f` interactivement (`git push origin main`
depuis un terminal où la clé `leHub` est déverrouillée ; la session
d'audit ne peut pas le faire). L'exécutant vérifie ensuite par
`git ls-remote`/`fetch` que `origin/main` pointe sur le SHA attendu et
l'enregistre ; si la pointe a bougé, valider le SHA réellement présent
sur l'origine au moment du clonage et le consigner — ne jamais présumer.

### 1. Clonage exact (hors OneDrive)
Clone frais dans un répertoire temporaire hors espace de travail
(ex. `%TEMP%\kilo\validation-finale`), clone HTTPS du dépôt public
`https://github.com/Maitr-Source/mot-zoom.git` (aucune authentification
requise), `checkout` du SHA exact enregistré en §0. Consigner :
`git rev-parse HEAD`, `git status` (arbre propre exigé — tout écart =
anomalie). Le clone est jetable ; seuls les artefacts rapportés (§6)
repartent dans le dépôt principal.

### 2. Versions (avant toute compilation)
Capturer dans les sorties archivées : `lean --version`, `lake --version`,
`python --version`, contenu de `lean/lean-toolchain`, révision Mathlib
lue dans `lean/lake-manifest.json` (et vérification qu'elle vaut
`fc4f59e…`/`v4.36.0`), OS hôte. Toute divergence avec les versions
documentées (`docs/tcb.md` §2) est une anomalie à rapporter, pas à
« corriger » en silence.

### 3. Dépendances et compilation dans le clone
Dans `lean/` du clone, séquentiellement : `lake exe cache get`, puis
`lake build`, puis `lake build mots_verifie`.
- Tenter un cache vierge (variable d'environnement de cache pointée dans
  la zone du clone) pour forcer le téléchargement ; si le cache local
  est réutilisé malgré tout, le documenter honnêtement (surface §2.3
  de `docs/tcb.md`, décision Phase 9 inchangée).
- Protocole d'échecs transitoires : en cas d'erreur de lecture
  `.olean` sous build parallèle, relancer jusqu'à convergence
  (max. 3 relances, chacune consignée avec module touché) ; au-delà,
  anomalie. Règle : jamais de build vert déclaré sans sortie réelle.

### 4. Porte automatisée des axiomes — `tools/check_axioms.py` (nouveau)
Script livré dans le dépôt principal, exécuté contre le clone puis
contre l'arbre local. Spécification :
- Entrées : répertoire cible (clone ou dépôt), sortie Lean optionnelle
  pré-capturée sinon lance `lake env lean Mots/Axioms.lean` dans
  `<cible>/lean` (capture UTF-8 propre, pas de redirection shell).
- Attentes **dérivées de l'arbre ciblé** : la liste des théorèmes est
  lue dans `lean/Mots/Axioms.lean` de la cible (lignes `#print axioms`) —
  le script est donc juste sur l'arbre à 33 comme sur celui à 53.
- Vérifications (échec = exit ≠ 0, violations itemisées) :
  1. code de sortie Lean = 0 ;
  2. chaque théorème attendu présent exactement une fois dans la sortie
     (lignes `'X' depends on axioms: […]` ou `'X' does not depend on any axioms`) ;
  3. ensemble d'axiomes de chaque théorème ⊆ {`propext`,
     `Classical.choice`, `Quot.sound`} (sous-ensembles et ensemble vide
     acceptés) ;
  4. aucun `sorryAx` ni `Lean.ofReduceBool` nulle part (stdout, stderr,
     lignes non parsées) ;
  5. les 7 théorèmes critiques de la mission sont présents (liste
     minimale codée en dur, indépendante de l'arbre).
- Tests du script (`tests/test_check_axioms.py`, sans Lean) : sorties
  synthétiques — cas nominal, sous-ensemble d'axiomes, « does not
  depend », `sorryAx`, `Lean.ofReduceBool`, axiome inconnu supplémentaire,
  théorème manquant, doublon, théorème critique absent : la porte doit
  échouer sur chacun des cas interdits, passer sur les cas licites.
- Intégration CI : remplacer le bloc `grep` du job lean dans
  `.github/workflows/certification.yml` par
  `python tools/check_axioms.py` (sortie affichée inchangée pour
  l'audit visuel), après l'étape de build.

### 5. Dépendances transitives des théorèmes critiques
- **Axiomes (transitif par construction)** : `#print axioms` donne
  l'ensemble transitif pour chacun des 7 critiques — la porte §4
  l'exige déjà ligne par ligne ; le rapport reproduit la table.
- **Déclarations (transitif, meilleur effort)** : tenter un relevé
  méta-programme jetable dans le clone (BFS sur les constantes utilisées
  via `Expr.getUsedConstants`, intersection `Mots.*`) pour lister, par
  théorème critique, ses dépendances internes transitives. Si l'API
  résiste, repli explicite : table de dépendances directes issue de la
  lecture des preuves (`docs/audit-mathematique-preuves.md` §6),
  marquée « lecture » et non « relevé mécanique ».

### 6. Exécution de contrôle et archivage
Dans le clone : `lake env lean --run Mots/Reference.lean`, puis fumée
de l'exécutable frais (`mots_verifie chien --dico clotures/chien.txt`,
code 0 attendu). Archiver dans le dépôt principal sous
`docs/validation-finale-sorties/` : versions, log complet du build
(un échec transitoire proprement relancé est conservé tel quel),
sortie axiomes complète du clone, sortie de la porte (clone + arbre
local), exemples, fumée exécutable, relevés §5 — avec un index
`README` local reliant chaque fichier à sa commande. La sortie
d'axiomes du clone doit être **identique** à
`docs/audit-axiomes-sortie.txt` déjà archivée (53 lignes) ; toute
différence est une anomalie à expliquer dans le rapport.

### 7. Rapport de validation finale
Nouveau `docs/validation-finale-preuves.md` dans le dépôt principal :
SHA cloné et preuve de clonage (commandes), versions réelles, commandes
exactes exécutées dans l'ordre, sorties (extraits + renvois d'archive),
table des 7 critiques (axiomes transitifs, dépendances §5), anomalies
rencontrées (relances, cache, écarts), et verdict en trois volets
séparés : (a) compilation reproduite sur clone frais au SHA… ;
(b) contrôle d'axiomes reproduit et porte automatisée verte ;
(c) aucune conclusion nouvelle sur l'implémentation Python (Niveau A
inchangé). Mettre à jour `CERTIFICATION.md` (section dédiée) et les
compteurs de tests si le script ajoute des tests ; commit dans le
dépôt principal, non poussé sauf instruction.

## Hors périmètre

- Réécriture ou « amélioration » de preuves existantes (interdit sans
  nécessité démontrée ; une anomalie réelle stoppe et escalade).
- Reconstruction Mathlib depuis les sources (décision Phase 9).
- Machine physiquement distincte/VM (un seul hôte disponible : la
  « machine propre » est réalisée comme clone frais + `.lake` vierge +
  toolchain épinglée ; limite à énoncer dans le rapport).
- Certification de `mots.py` (toujours Niveau A testé, non prouvé).

## Questions ouvertes résiduelles (défauts proposés, non bloquants)

1. Taille de l'archive du log de build complet (~18 000 lignes) :
   défaut = archiver intégralement (mission §6 « toutes les sorties »).
2. Le relevé §5 des dépendances déclaratives transitives est en
   meilleur effort avec repli documenté ; défaut = inclus, mais
   jamais présenté comme équivalent au contrôle d'axiomes.
