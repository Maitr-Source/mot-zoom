# Plan — Audit contradictoire des preuves mathématiques de mot-zoom

## Contexte et prémisses corrigées (vérifiées dans le code, 2026-12-14)

- **Axiomes : le compte « 23 » de la mission est périmé.** `lean/Mots/Axioms.lean`
  contient **33** commandes `#print axioms` (lignes 16–48 ; le 34e grep est un
  commentaire l. 9). La documentation annonçant 33 est donc exacte *en nombre*,
  mais pas en couverture : les modules `Mots.*` déclarent **85** `theorem`/`lemma`
  et `lean/Main.lean` un de plus (`isSigmaWord_eq_isSigmaWordB`, l. 54). Le vrai
  écart n'est pas « 10 contrôles manquants » mais l'absence de contrôle direct
  pour des théorèmes importants, notamment :
  - parsing/alphabet/spécification : `parseDict_subset_sigma` (`Spec.lean:281`),
    `parseDict_length_ge` (`Spec.lean:287`), `chainOk_sound` (`Verify.lean:37`) ;
  - complétude des successeurs (mission §2) : `mem_successorsL_of_step`
    (`Search.lean:68`), `step_of_mem_successorsL` (`Search.lean:63`),
    `mem_deletions_of_supOp`/`mem_swaps_of_intOp` (`Search.lean:54/58`),
    `mem_successors` (`Basic.lean:102`) ;
  - invariant DP (mission §3) : `segInv_self`, `segInv_insert_swap`, `segInv_del`,
    `segInv_notMem_full_of_swap`, `segInv_notMem_full_of_del` (`DP.lean:108–161`),
    `mem_swapSuccs`, `mem_delSuccs`, `step_length_cases` ;
  - pont exécutable : `Main.isSigmaWord_eq_isSigmaWordB` (`Main.lean:54`, hors
    bibliothèque `Mots`, jamais imprimé) ; exemples `exemple*_eq` (par `decide`).
  Rappel méthodologique pour l'auditeur : `#print axioms` d'un théorème terminal
  couvre transitivement ses dépendances *utilisées* ; l'audit doit distinguer
  « non imprimé mais couvert transitivement » de « non couvert du tout ».
- **D4 : la contradiction est documentaire, pas d'implémentation.**
  `docs/specification.md` §6.2 (l. 236) : minimiser le tuple, puis note l. 257
  (« l'implémentation auditée maximise ») qui vise l'ancienne v1 de
  `docs/audit.md`/`archive/`, pas le code actuel. La règle figée §10 (l. 354–355),
  `lean/Mots/Order.lean` (`Better`/`pick`), `mots.py` (repli DP) et
  `tests/test_reference_comparison.py:94` (`test_tie_break_lexicographique`)
  convergent : **plus petit tuple**. Restent à harmoniser : la note l. 257 et les
  points « à valider » l. 292/304 qui contredisent la décision figée §10.
- **Contrainte mission respectée structurellement :** Phase A = audit en lecture
  seule + présentation des résultats ; **aucune modification** (preuves, axiomes,
  docs, tests) avant le point d'arrêt. Les ajouts `#print axioms` et
  l'harmonisation D4 sont post-point d'arrêt. Toute modification de preuve exige
  une nécessité démontrée dans le rapport (défaut exhibé), sinon interdite.

## Phase A — Audit (lecture seule, aucun changement)

### A1. Inventaire exhaustif et contrôle d'axiomes (mission §1)
1. Extraire la liste complète des `theorem`/`lemma` de `lean/Mots/*.lean` et
   `lean/Main.lean` (85 + 1) ; la croiser avec les 33 `#print axioms` existants ;
   classer chaque théorème : *critique terminal* (cité par la certification),
   *important interne* (complétude, SegInv, parsing — utilisés dans une preuve
   terminale), *auxiliaire* (Order helpers, `best_zero/succ`, unfoldings).
2. Lister précisément les importants non contrôlés directement (base : §Contexte
   ci-dessus, à confirmer par l'inventaire) et estimer leur couverture transitive
   via les `#print axioms` réels relancés (`lake env lean Mots/Axioms.lean`).
3. Relancer le contrôle et **archiver la sortie complète** (Phase B décidera du
   fichier committé ; en Phase A, la capturer dans le rapport).
   Critère : seuls `[propext, Classical.choice, Quot.sound]` attendus ;
   tout `sorryAx`/`Lean.ofReduceBool` = anomalie bloquante à rapporter.

### A2. Audit de `Mots.optimal` (mission §2) — lecture + falsification
Lire `Search.lean` (`best_valid:131`, `best_dominates:152`, `optimal:186`,
`optimal_longest:210`), `Basic.lean` (`Reach.nodup:183`, `length_ge:202`,
`mem_successors:102`), `Search.lean:40–68` (complétude `successorsL`).
Vérifier point par point : (i) borne de carburant de `optimal` (énoncé exact,
suffisance vis-à-vis de `|insert start D| − 1` et de l'absence de répétitions) ;
(ii) exhaustivité bidirectionnelle de `successorsL` (`mem_successorsL_of_step`,
`step_of_mem_successorsL`) ; (iii) `best_valid` (admissibilité + tête) ;
(iv) domination universelle (`best_dominates` + induction carburant) ;
(v) cohérence `optimal_longest`/`optimal` (même carburant).
Falsification active : fichier Lean temporaire (hors dépôt ou jetable) évaluant
`best` contre une énumération brute-force indépendante sur tout le petit domaine
(alphabet `{a,b}`, mots ≤ 3, tous `D` finis bornés, `m` ∈ {1,2}) — tout écart
entre l'optimum énuméré et `best` = contre-exemple à rapporter, sinon consigner
le périmètre réellement balayé.

### A3. Audit de `bestDP_eq_best` / `SegInv` (mission §3)
Lire `DP.lean:41–279` : lemmes `segInv_insert_swap` (extension après interversion),
`segInv_del` + `segInv_notMem_full_of_*` (inaccessibilité après suppression,
réinitialisation des visités), `bestDP_valid/dominates/optimal`, puis l'énoncé
exact de `bestDP_eq_best:279` (état initial, carburant). Confronter aux usages réels :
état initial de la DP Python (`Jeu` dans `mots.py` : visités = `{start}`) et moteur
de l'application (`Main.lean` appelle `best`, pas `bestDP` — l'égalité sert de pont
DP↔`best`, cf. Phase 4 du dossier). Vérifier que le carburant de l'énoncé suffit
pour les états atteignables depuis l'état initial de l'application.
Falsification : même balayage exhaustif qu'A2, cette fois `bestDP` vs `best` directs.

### A4. Audit D4 (mission §4) — détermination de la règle
1. Recenser toutes les mentions : `specification.md` (§6.2 l. 236/257, §7 l. 292/304,
   §10 l. 354), `Order.lean` (`Better`), `mots.py` (repli), tests de départage,
   `docs/certification.md`/`CERTIFICATION.md`.
2. Conclure la règle voulue à partir de la hiérarchie documentaire (§10 figée >
   §6.2 historique > note sur v1) et de la convergence code/preuves/tests.
3. Concevoir le **contre-exemple minimal** distinguant petit vs grand tuple :
   rechercher par force brute (script Python jetable) une instance où deux chemins
   admissibles ont même longueur maximale et même longueur de mot final mais des
   tuples distincts, de sorte que les deux lectures choisissent des suites
   différentes ; vérifier qu'aucun troisième chemin ne dépasse ces critères.
   (Attention piège : un chemin plus long via les deux branches invalide l'exemple.)
4. Vérifier si `test_tie_break_lexicographique` existant distingue déjà les deux
   lectures ou seulement un départage quelconque.

### A5. Vérification indépendante en environnement propre (mission §5)
Copier `lean/` seul (sources + manifeste + toolchain, sans `.lake`) dans un
répertoire temporaire neuf ; y exécuter, en séquence explicite : versions
(`lean --version`, `lake --version`, `python --version`), `lake exe cache get`
(Mathlib épinglée `fc4f59e…`), `lake build`, `lake build mots_verifie`,
`lake env lean Mots/Axioms.lean`, `lake env lean --run Mots/Reference.lean`,
`python -B -m unittest discover -s tests` (depuis le dépôt pour cette dernière).
Capturer chaque sortie horodatée dans le rapport. Contraintes connues : builds
séquentiels (verrous OneDrive), cache Mathlib téléchargé plutôt que reconstruit
(surface §2.3 de `docs/tcb.md`, assumée), durée constatée ~15 min avec cache.
**Règle d'honnêteté :** toute étape non réellement exécutée est marquée
« non exécuté » avec la raison — jamais déclarée vérifiée.

### A6. Rapport d'audit et point d'arrêt
Rédiger le rapport (emplacement proposé : `docs/audit-mathematique-preuves.md`) :
pour chaque théorème critique examiné — énoncé exact (cité), hypothèses, rôle,
dépendances (y compris axiomes), verdict (conforme / faille / non couvert),
preuves de falsification tentées et leurs périmètres. Sections dédiées :
inventaire axiomes + écarts, `optimal`, `bestDP_eq_best`/`SegInv`, D4
(détermination + contre-exemple), environnement propre (versions + sorties).
**STOP : présenter les résultats à l'utilisateur avant toute modification.**

## Phase B — Corrections bornées (après validation du point d'arrêt)

1. **Axiomes (§1 actions 3–7)** : ajouter les `#print axioms` des importants
   identifiés en A1 (liste fermée issue de l'inventaire ; candidats §Contexte).
   Pour `Main.isSigmaWord_eq_isSigmaWordB` (hors bibliothèque), défaut retenu :
   commande `#print axioms` dans `Main.lean` après le lemme (visible au build) —
   alternative écartée : importer l'exécutable dans la bibliothèque.
   Archiver la sortie complète régénérable (proposition :
   `docs/audit-axiomes-sortie.txt`, produite par la commande documentée) et
   corriger tous les comptes dans `CERTIFICATION.md`, `docs/tcb.md`,
   `docs/certification.md`, `docs/trust-boundary.md` pour énoncer exactement
   l'ensemble contrôlé (critère « important » explicite, nouveau total).
2. **D4 (harmonisation documentaire seule, sauf preuve contraire en A4)** :
   réécrire la note §6.2 l. 257 (l'attribuer à v1/archive ou la supprimer),
   fermer les points ouverts §7 l. 292/304 au profit de la règle §10, aligner
   toute mention restante. Ajouter le contre-exemple minimal d'A4 comme test
   nommé dans `tests/test_reference_comparison.py` (+ exemple Lean dans
   `Reference.lean` seulement si l'audit le justifie).
3. **Preuves** : ne toucher à aucun théorème sauf nécessité démontrée en Phase A
   (reproduction du défaut jointe au rapport) ; en cas de faille réelle, STOP et
   escalade — pas de correction silencieuse.
4. **Revalidation complète** : `lake build` + `lake build mots_verifie` +
   contrôle d'axiomes (sortie archivée mise à jour) + `Reference` +
   suite Python complète (compteurs de tests à jour partout) ; commit unique
   décrit par phase, non poussé sauf instruction contraire (push bloqué en
   session d'audit sans agent SSH — Phases 9/10).

## Hors périmètre explicite

- Reconstruction Mathlib depuis les sources (Phase 9, décision cache conservé).
- Exécution du run CI post-épinglage (attend le push utilisateur).
- Modification des règles du jeu D1–D5 ou de la sémantique `ν` (figées §10).
- Certification de l'exécution CPython (Niveau A assumé, inchangé).

## Questions ouvertes pour l'utilisateur

1. Emplacement d'archivage des sorties d'axiomes : fichier committé régénérable
   (`docs/audit-axiomes-sortie.txt`, recommandé) vs annexe au seul rapport ?
2. Le périmètre « environnement propre » d'A5 (copie fraîche + cache Mathlib
   téléchargé) suffit-il, ou exige-t-on une reconstruction depuis les sources
   (hors contraintes CI connues, durée très supérieure) ?
