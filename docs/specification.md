# Spécification mathématique — jeu des mots

**Statut.** Spécification du problème, indépendante de toute implémentation. Elle fixe le contrat que devront respecter l'algorithme de référence, les preuves et, séparément, l'implémentation Python. Elle n'est pas encore validée humainement et ne constitue pas une preuve.

**Portée.** Ce document définit les mots, le dictionnaire, la normalisation, les deux opérations, les chemins admissibles, la longueur et l'optimalité. Il ne définit aucun algorithme et n'affirme rien sur les performances. Les décisions D1–D5 de la section 7 sont celles retenues pour cette itération ; les points non tranchés sont signalés dans `docs/audit.md`.

---

## 1. Notations

- `ℕ = {0, 1, 2, …}`.
- `Σ = {a, b, …, z}` est l'alphabet de 26 lettres minuscules non accentuées.
- `Σ*` est l'ensemble des séquences finies d'éléments de `Σ`, y compris la séquence vide `ε`.
- Un **mot** est un élément de `Σ*`. On note `|w|` sa longueur et `w_i` son caractère d'indice `i`, pour `0 ≤ i < |w|`. Les indices sont numérotés à partir de 0.
- Pour `a, b ∈ Σ*`, `a · b` désigne la concaténation et `a ⊑ b` signifie que `a` est un préfixe de `b`.
- Un mot est distinct d'une **graphie brute** (chaîne Unicode quelconque) : la normalisation de la section 2 fait le passage de l'une à l'autre.
- Deux mots sont égaux s'ils ont la même longueur et les mêmes caractères aux mêmes positions.

> Convention d'entrée (hors règles du jeu). Le découpage d'un fichier en lignes et le retrait des espaces de bord d'un argument de ligne de commande sont des opérations d'analyse d'entrée. Le modèle mathématique reçoit un **token** déjà délimité, puis applique la normalisation. Cette convention doit être confirmée ; elle ne fait pas partie de la relation de transition.

---

## 2. Normalisation et alphabet

### 2.1 Normalisation

Soit `Raw` l'ensemble des chaînes Unicode. On définit une fonction partielle

```text
ν : Raw ⇀ Σ*
```

par l'algorithme suivant, appliqué à une graphie brute `r` :

1. passer `r` en minuscules ;
2. appliquer la décomposition canonique Unicode **NFD** ;
3. supprimer tous les caractères de catégorie Unicode `Mn` (marques non espacées) ;
4. si le résultat contient un caractère hors de `Σ`, la normalisation échoue (`ν(r)` est indéfini) ;
5. sinon, le résultat est `ν(r) ∈ Σ*`.

La longueur minimale n'intervient pas dans `ν` : elle est vérifiée séparément (section 3).

**Conséquences.**

- `ν("Élève") = "eleve"`, `ν("eleve") = "eleve"` : deux graphies qui ne diffèrent que par les accents (et/ou la casse) désignent le même mot. C'est la décision D2.
- `ν("ç") = "c"` : la cédille est une marque combinante.
- `ν("cœur")` est **indéfini**, car `œ` n'est pas décomposé en `oe` par NFD et n'appartient pas à `Σ`. De même pour `æ`, `ß`, `ø`, les apostrophes, les traits d'union, les chiffres et les espaces. Une translittération de ces caractères serait une règle supplémentaire, qui n'est pas retenue ici.
- La normalisation dépend de la version d'Unicode utilisée par l'implémentation. Le modèle Lean travaille directement dans `Σ*` ; la conformité de `ν` à une version donnée est un point de test et de documentation, pas un théorème sur Unicode.

### 2.2 Alphabet

L'alphabet du jeu est exactement `Σ = {a, …, z}`. Aucun mot du jeu ne contient d'accent, de majuscule, de chiffre, d'espace, d'apostrophe, de trait d'union, de ligature ou de ponctuation.

Un **mot normalisé admissible** pour un paramètre `m ∈ ℕ`, `m ≥ 1`, est un mot `w ∈ Σ*` tel que `|w| ≥ m`. La valeur par défaut est `m = 2` ; elle est paramétrable (D2), mais le dictionnaire fourni est construit pour `m = 2`. L'intervalle exact autorisé pour `m` reste à valider.

---

## 3. Dictionnaire

Pour `m ∈ ℕ`, `m ≥ 1`, le dictionnaire `D_m` est un ensemble fini de mots :

```text
D_m ⊆ { w ∈ Σ* : |w| ≥ m }.
```

C'est un **ensemble** : un mot y figure au plus une fois. Il n'y a pas de multiplicité, pas d'ordre, pas de doublon sémantique.

Selon D5, `D_m` est construit à partir de Lexique 3.83 (fréquences films + livres), en ne retenant que les entrées non capitalisées de la source, avec un seuil de fréquence cumulée `≥ 0,1` par million et une longueur `≥ 2`. Les graphies retenues sont normalisées par `ν` ; une entrée dont `ν` est indéfini, ou dont la longueur normalisée est inférieure à `m`, est exclue. Pour `m = 2`, le fichier fourni contient **85 574 mots**.

**Hypothèses.**

- `D_m` est fini et non vide pour la valeur `m = 2` utilisée ici.
- Toute preuve qui dépend de la cardinalité, de la longueur maximale ou de la structure de `D_m` doit prendre ces propriétés comme hypothèses explicites, ou les vérifier sur les données.
- Le fait que le fichier contienne 85 574 mots est une propriété des données, pas une conséquence des règles du jeu.
- La provenance et le filtre exacts de D5 doivent être figés ; une modification du dictionnaire change l'instance du problème.

Le dictionnaire du modèle est `D_m`. Dans la suite, on écrit `D` pour `D_m` lorsque `m` est fixé.

---

## 4. Opérations et relation de transition

### 4.1 Suppression d'une lettre

Pour `a ∈ Σ*` et `0 ≤ i < |a|`, on définit `del(a, i) ∈ Σ*` comme la séquence de longueur `|a| - 1` obtenue en retirant le caractère d'indice `i` :

```text
del(a, i)_k = a_k        si k < i,
del(a, i)_k = a_{k+1}    si k ≥ i.
```

La **relation de suppression pure** est

```text
SupOp(a, b)  ⇔  ∃ i, 0 ≤ i < |a|,  b = del(a, i).
```

- `SupOp(a, b)` implique `|b| = |a| - 1`.
- Si `a` contient des lettres répétées, plusieurs indices `i` peuvent produire le même `b`. La relation est existentielle : cela ne crée pas plusieurs transitions, seulement plusieurs témoins.

### 4.2 Interversion de deux lettres

Pour `a ∈ Σ*` et `0 ≤ i < j < |a|`, on définit `swp(a, i, j) ∈ Σ*` comme le mot de même longueur obtenu en échangeant les caractères d'indices `i` et `j` :

```text
swp(a, i, j)_i = a_j,
swp(a, i, j)_j = a_i,
swp(a, i, j)_k = a_k   pour k ∉ {i, j}.
```

La **relation d'interversion pure** est

```text
IntOp(a, b)  ⇔  ∃ i, j, 0 ≤ i < j < |a|,
                a_i ≠ a_j  et  b = swp(a, i, j).
```

- La condition `a_i ≠ a_j` est la décision D3 : échanger deux lettres identiques ne constitue pas une transition. Sans elle, on aurait `b = a`, c'est-à-dire une boucle sur soi-même.
- `IntOp(a, b)` implique `|b| = |a|` et `b ≠ a`.
- `IntOp` est symétrique : `IntOp(a, b) ⇔ IntOp(b, a)`.
- Si `a` contient des lettres répétées, plusieurs paires `(i, j)` peuvent produire le même `b` ; la relation reste existentielle.

### 4.3 Relation de transition

Pour un dictionnaire `D = D_m` et une longueur minimale `m`, la **relation de transition** est

```text
T_{D,m}(a, b)  ⇔  ( SupOp(a, b) ∨ IntOp(a, b) )
                  ∧ b ∈ D
                  ∧ |b| ≥ m.
```

Autrement dit : une seule opération est appliquée, et le mot obtenu doit être un mot du dictionnaire respectant la longueur minimale. La condition `|b| ≥ m` est redondante avec `b ∈ D` (section 3), mais elle est conservée pour rendre la règle explicite.

**Propriétés élémentaires.**

1. **Une seule opération.** `SupOp` et `IntOp` sont incompatibles, car elles imposent des longueurs différentes (`|a| - 1` contre `|a|`). Une transition n'est donc jamais la composition de deux opérations.
2. **Longueur non croissante.** `T(a, b)` implique `|b| ≤ |a|`, avec égalité si et seulement si l'opération est une interversion.
3. **Irréflexivité.** `T(a, a)` est faux : une suppression change la longueur, et une interversion avec `a_i ≠ a_j` change le mot.
4. **Source non contrainte.** `T(a, b)` ne demande pas `a ∈ D`. Cette asymétrie est nécessaire pour le mot de départ (D1). Pour tous les mots d'un chemin autres que le premier, l'appartenance à `D` résultera de la définition du chemin.
5. **Cible contrainte.** Tout mot atteint par une transition appartient à `D`.

---

## 5. Chemins et chemins admissibles

### 5.1 Définitions

Soit un mot de départ `s ∈ Σ*` et `m` la longueur minimale.

Un **chemin** est une suite finie non vide de mots

```text
p = (p_0, p_1, …, p_k),   k ≥ 0,   p_i ∈ Σ*.
```

Sa **longueur** est le nombre de mots :

```text
ℓ(p) = k + 1,
```

et son nombre d'**opérations** est `k`. Maximiser `ℓ(p)` ou maximiser le nombre d'opérations est équivalent (décalage de 1).

Le chemin `p` est **admissible** pour `(s, D, m)` si et seulement si :

1. `p_0 = s` ;
2. `p_i ∈ D` pour tout `i ∈ {1, …, k}` ;
3. `T_{D,m}(p_{i-1}, p_i)` pour tout `i ∈ {1, …, k}` ;
4. les mots sont deux à deux distincts : `i ≠ j ⇒ p_i ≠ p_j` ;
5. `|p_i| ≥ m` pour tout `i ∈ {0, …, k}`.

La condition 5 est une hypothèse sur le départ et une conséquence du dictionnaire pour les autres mots. La condition 4 interdit toute répétition, y compris un retour à un mot déjà visité par une interversion.

**Domaine des instances.** On ne considère que les départs `s ∈ Σ*` avec `|s| ≥ m`. Un départ dont la normalisation est indéfinie, ou dont la longueur est strictement inférieure à `m`, est hors du domaine : le problème est rejeté (ou signalé), et aucune suite n'est revendiquée. Ce point devra être confirmé pour la CLI (voir l'audit).

### 5.2 Variante stricte

L'option `--strict` de D1 remplace la condition 2 par :

```text
2'. p_i ∈ D pour tout i ∈ {0, …, k},
```

c'est-à-dire que le mot de départ doit lui aussi appartenir à `D`. Toutes les autres conditions sont inchangées. La variante est une **restriction** de l'ensemble des chemins admissibles : tout chemin strictement admissible est admissible.

### 5.3 Existence et finitude

Pour tout `s ∈ Σ*` avec `|s| ≥ m`, le chemin `(s)` est admissible : il n'a aucune transition à vérifier et `s` est bien défini. L'ensemble des chemins admissibles n'est donc pas vide.

Il est fini. En effet, le long d'un chemin, les longueurs ne croissent jamais (§4.3, propriété 2), et les mots `p_1, …, p_k` sont des éléments distincts de `D`, donc `k ≤ |D|`. Ainsi :

```text
ℓ(p) = k + 1 ≤ |D| + 1.
```

Comme `p_0 = s` et `p_i ∈ D` pour `i ≥ 1`, un chemin admissible est une suite de mots pris dans l'ensemble fini `{s} ∪ D`, de longueur bornée. L'ensemble des chemins admissibles est donc fini.

### 5.4 Exemples de lecture

Ces exemples utilisent de petits dictionnaires abstraits ; ils illustrent les définitions, pas le dictionnaire français.

1. **Suppression et témoins multiples.** Soit `D = {ab}` et `s = aab`. Les indices `0` et `1` donnent tous deux `del(aab, 0) = del(aab, 1) = ab`. Il y a une seule transition `T(aab, ab)`, pas deux.
2. **Interversion et lettres identiques.** Soit `D = {aba}` et `s = aab`. Échanger les positions `1` et `2` (`a` et `b`, distinctes) donne `aba`, donc `T(aab, aba)` est vraie. Échanger les positions `0` et `1` (`a` et `a`, identiques) redonne `aab` : ce n'est pas une transition (D3).
3. **Cible hors dictionnaire.** Avec `D = {ab}`, `T(abc, ac)` est faux si `ac ∉ D`, même si `ac` s'obtient bien en supprimant `b`.
4. **Départ hors dictionnaire.** Avec `D = {bcde, abcd, abc, ab}` et `s = abcde ∉ D`, le chemin `(abcde, bcde)` est admissible et **maximal** (aucune extension), mais il est plus court que `(abcde, abcd, abc, ab)`, qui est **maximum**. C'est l'illustration de la distinction de la section 6.
5. **Départage.** Avec `D = {ab, ac}` et `s = abc`, les deux chemins `(abc, ab)` et `(abc, ac)` sont optimaux (longueur 2, mot final de longueur 2). Le deuxième critère de D4 départage : le tuple minimal est `(abc, ab)`.

---

## 6. Objectif d'optimisation

### 6.1 Maximum et optimalité

Pour `s ∈ Σ*`, `|s| ≥ m`, soit `P(s, D, m)` l'ensemble des chemins admissibles. On pose

```text
ℓ*(s, D, m) = max { ℓ(p) : p ∈ P(s, D, m) }.
```

Ce maximum existe : `P` est fini et non vide (§5.3). Un chemin `p*` est **optimal** si

```text
p* ∈ P(s, D, m)   et   ℓ(p*) = ℓ*(s, D, m).
```

Un chemin est **maximal** si aucune extension immédiate n'est possible : il n'existe pas de mot `v` tel que `p ⌢ (v)` soit encore admissible. Un chemin maximal n'est pas nécessairement optimal : l'exemple 4 de §5.4 montre un chemin maximal de longueur 2 et un chemin optimal de longueur 4.

La spécification exige le **maximum**, pas seulement un chemin maximal. Un algorithme qui s'arrête au premier chemin sans successeur ne satisfait pas, en général, cette exigence.

### 6.2 Départage des ex æquo (D4)

Parmi les chemins optimaux, D4 impose deux critères successifs :

1. **Mot final le plus court** : minimiser `|p_k|`.
2. **Suite lexicographiquement croissante** : minimiser le tuple `(p_0, p_1, …, p_k)` au sens de l'ordre lexicographique.

On définit l'ordre sur les mots `Σ*` par l'ordre lexicographique usuel : on compare les caractères au premier indice où les mots diffèrent (ordre `a < b < … < z`) ; si l'un est un préfixe propre de l'autre, le plus court est le plus petit. L'ordre sur les tuples de même longueur est l'ordre lexicographique produit : on compare la première coordonnée où les tuples diffèrent, et un tuple plus court n'intervient pas ici puisque tous les chemins optimaux ont la même longueur `ℓ*`, donc le même nombre `k` de coordonnées.

Formellement, on commence par la longueur finale minimale parmi les chemins optimaux :

```text
m_fin(s, D, m) = min { |p_k| : p ∈ P(s, D, m), ℓ(p) = ℓ*(s, D, m) } ,
```

puis l'ensemble des résultats retenus est

```text
O(s, D, m) = { p ∈ P(s, D, m) : ℓ(p) = ℓ*(s, D, m)
                                  et |p_k| = m_fin(s, D, m) } ,
```

et le résultat est l'unique élément de `O` minimisant le tuple `(p_0, …, p_k)`.

**Proposition (unicité).** Le résultat est unique. Deux chemins optimaux distincts ont le même nombre de coordonnées ; l'ordre lexicographique sur les tuples est total, donc il existe un plus petit tuple et un seul.

**Lecture de D4.** D4 dit « suite lexicographiquement croissante (comparaison de tuples) ». La présente spécification l'interprète comme : **le plus petit tuple l'emporte**. Lecture confirmée et figée en §10 (v2) : le modèle Lean (`Order.lean`), l'implémentation actuelle (`mots.py`) et les tests appliquent tous le plus petit tuple. La remarque historique selon laquelle l'*ancienne* version auditée (`archive/mots_v1.py`, voir `docs/audit.md`) maximisait le tuple ne concerne pas le code actuel. Si la règle devait un jour être inversée, seule la direction du troisième critère changerait ; les définitions de chemin et d'optimalité resteraient identiques. Contre-exemple distinguant les deux lectures : `docs/audit-mathematique-preuves.md` §4.

**Remarque.** Le critère « mot final le plus court » est secondaire : il ne s'applique qu'après avoir fixé la longueur maximale `ℓ*`. Il ne faut pas le confondre avec un objectif de minimisation de la longueur du chemin.

---

## 7. Décisions retenues pour cette itération

Les décisions suivantes sont reproduites telles quelles. Elles ne sont pas modifiées par les définitions ci-dessus ; elles en fixent les choix.

**D1.**
> Le mot de départ n'a pas besoin d'appartenir au dictionnaire ; tous les mots suivants doivent y appartenir. Une option `--strict` permettra de l'exiger.

**D2.**
> Normalisation : minuscules, accents supprimés via NFD, alphabet a-z uniquement, longueur minimale 2 (paramétrable). Deux graphies ne différant que par les accents sont le même mot.

**D3.**
> Interversion = transposition de deux positions distinctes. Échanger deux lettres identiques ne constitue pas une transition (a = b n'est pas une transition).

**D4.**
> Objectif : maximiser `len(chemin)`. Départage des ex æquo : (a) mot final le plus court, puis (b) suite lexicographiquement croissante (comparaison de tuples).

**D5.**
> Dictionnaire : Lexique 3.83 (fréquences films+livres), entrées non capitalisées seulement, seuil de fréquence cumulée ≥ 0,1 par million, longueur ≥ 2 → 85 574 mots.

### 7.1 Conséquences formelles

| Décision | Traduction dans ce document |
|---|---|
| D1 | Condition 2 de §5.1 : `p_i ∈ D` seulement pour `i ≥ 1` ; variante `--strict` en §5.2. Le départ reste soumis à `Σ*` et à une longueur au moins égale à `m`. |
| D2 | Normalisation `ν` en §2.1 ; alphabet `Σ` en §2.2 ; longueur minimale `m` en §3 ; équivalence des graphies accentuées. |
| D3 | Condition `a_i ≠ a_j` dans `IntOp` en §4.2. |
| D4 | Maximisation de `ℓ` en §6.1 ; départage en §6.2. |
| D5 | Construction de `D_m` en §3 ; `D_2` contient 85 574 mots. |

Les points suivants ne sont **pas** tranchés par D1–D5 et restent à valider : alphabet du mot de départ, comportement à `|s| = m`, validation de `--min`, traitement des ligatures et caractères hors `a-z`, politique de budget, sémantique exacte de `--arbre`, et niveau de garantie de l'implémentation Python. (La direction du départage lexicographique, autrefois ouverte, est tranchée en §10 : plus petit tuple.) La liste détaillée figure dans `docs/audit.md`, section 6.

---

## 8. Hypothèses, limites et non-garanties

1. **Domaine.** `s ∈ Σ*`, `|s| ≥ m` ; `D = D_m` est fini et non vide pour `m = 2`. Un départ de longueur inférieure à `m` est hors domaine. Un dictionnaire infini ou modifié en cours d'exécution sort du cadre.
2. **Dictionnaire.** Le contenu exact de `D` est celui de D5 ; les propriétés structurelles (cardinalité, longueur maximale, composantes d'interversion) sont des propriétés des données, à vérifier et à documenter, pas des théorèmes généraux.
3. **Normalisation.** `ν` dépend d'Unicode et de la version de Python. Le modèle Lean raisonne directement sur des listes de caractères, sans normalisation ; la correspondance entre les deux est une obligation de test et de documentation séparée.
4. **Existence.** Le maximum `ℓ*` existe grâce à la finitude de `D` et à la décroissance des longueurs le long d'une transition. Aucune hypothèse de connexité du graphe n'est nécessaire.
5. **Complexité.** La spécification ne dit rien du temps de calcul. L'énumération exhaustive peut être exponentielle ; c'est un sujet d'analyse algorithmique, pas une règle du jeu.
6. **Implémentation.** Aucune implémentation Python n'est certifiée par ce document. L'ancienne version auditée (`archive/mots_v1.py`) diverge au moins sur le départage et sur l'arrêt à la longueur minimale ; elle utilise des budgets qui peuvent tronquer la recherche. Ces écarts sont décrits dans `docs/audit.md` et devront être corrigés ou explicitement acceptés avant toute revendication de conformité. (L'implémentation actuelle, `mots.py`, suit le départage figé en §10.)
7. **Tie-break.** L'interprétation de D4 comme « plus petit tuple » est confirmée en §10 (v2) et appliquée par le modèle Lean, `mots.py` et les tests. Si elle changeait un jour, seules les définitions de §6.2 changeraient ; les sections 1 à 5 resteraient valables.
8. **Portée de la preuve.** Même une preuve Lean de l'algorithme de référence ne prouverait pas, à elle seule, que le fichier Python exécute cet algorithme. La liaison Python ↔ spécification est un travail distinct (Jalon 6).

---

## 9. Exigences et couverture prévue

Le tableau indique **où** chaque exigence est vérifiée et **ce qui l'est réellement** au 13/12/2026. Lean **4.36.0** et Mathlib **v4.36.0** sont installés et les preuves vivent dans `lean/` (voir `docs/lean.md`). La colonne « État » distingue quatre statuts : *prouvé (Lean)* (théorème machine-vérifié sur le **modèle formel**), *testé* (des tests exécutés couvrent les cas listés, sans valeur de preuve universelle), *argument papier* (raisonnement non machine-vérifié), *non couvert* (rien ne l'établit, à ne jamais présenter comme vérifié).

> **Attention.** « Prouvé (Lean) » porte sur le modèle de `lean/Mots/*.lean`, jamais sur le fichier `mots.py`. L'**algorithme** de la DP Python est lui-même prouvé égal à la référence (`bestDP_eq_best`) ; la fidélité du code Python et la normalisation Unicode restent testées/auditées, non prouvées (R21, R1–R4). L'exécutable `mots_verifie` (Niveau B partiel) exécute le moteur prouvé `Mots.best`, mais son I/O et son interface ne sont pas prouvés. Voir `docs/lean.md`, section « Ce qui n'est pas prouvé ».

| # | Exigence | Vérification prévue | État au 13/12/2026 |
|---|---|---|---|
| R1 | Normalisation : minuscules, NFD, suppression des accents | test (Unicode réel) + preuve Lean (modèle abstrait) | testé (`tests/test_normalisation.py`) ; **non formalisé** (Lean postule des mots sur `Char`) |
| R2 | Alphabet `a-z` uniquement ; rejet des caractères hors alphabet | test + preuve Lean | testé (idem) ; **prouvé (Lean) sous entrées `Σ`** (`Reach.sigmaWord`, `sigma_lex_iff`) ; le rejet en CLI est testé (la preuve suppose des entrées dans `Σ`) |
| R3 | Longueur minimale `m`, avec `m = 2` par défaut | test + preuve Lean | testé (idem + `test_paths.py`) ; **prouvé (Lean)** au niveau de `Step` (`m ≤ b.length`) |
| R4 | Deux graphies ne différant que par les accents = même mot | test + preuve Lean (sur le modèle normalisé) | testé (idem) ; **non formalisé** |
| R5 | Construction de `D` selon D5 (source, filtre, 85 574 mots) | test de données | reconstruction reproductible, même SHA-256 ; **non prouvé** |
| R6 | Finitude de `D` | preuve Lean (hypothèse explicite) | **prouvé (Lean)** : `D : Finset Word` est fini par type ; la finitude du fichier réel est une hypothèse de données |
| R7 | Suppression = retrait d'exactement une lettre | test + preuve Lean | testé (`test_transitions.py`) ; **prouvé (Lean)** (`SupOp`, `isDel_iff`) |
| R8 | Interversion = échange de deux positions distinctes, lettres distinctes (D3) | test + preuve Lean | testé (idem) ; **prouvé (Lean)** (`IntOp`, `isSwp_iff`) |
| R9 | Une seule opération par transition | test + preuve Lean | testé (idem) ; **prouvé (Lean)** (`Step`, `stepB_iff`) |
| R10 | Cible d'une transition dans `D` et de longueur `≥ m` | test + preuve Lean | testé (idem) ; **prouvé (Lean)** (`Step`, `stepB_iff`) |
| R11 | Départ hors `D` autorisé (D1) | test + preuve Lean (théorème avec hypothèse) | testé (`test_paths.py`, `test_reference_comparison.py`) ; **prouvé (Lean)** (`optimal` n'exige pas `start ∈ D`) |
| R12 | Variante `--strict` : départ dans `D` | test + preuve Lean | testé (`test_verifier_suite.py`, CLI) ; **prouvé (Lean) au niveau modèle** (`optimal_strict` sous `start ∈ D`) |
| R13 | Chemin non vide et premier mot = départ | test + preuve Lean | testé (plusieurs fichiers) ; **prouvé (Lean)** (`PathFrom`, `Reach.head`) |
| R14 | Absence de répétition dans un chemin | test + preuve Lean | testé (plusieurs fichiers) ; **prouvé (Lean)** (`Reach.nodup`) |
| R15 | Longueurs `≥ m` le long du chemin | test + preuve Lean | testé (`test_paths.py`, `test_transitions.py`) ; **prouvé (Lean)** (`Reach.length_ge`) |
| R16 | Terminaison de l'algorithme de référence | preuve Lean | **prouvé (Lean)** : `best` est structurellement récursif sur le carburant ; `optimal` s'applique avec `fuel = \|insert start D\| - 1` |
| R17 | Optimalité : maximum de longueur, pas seulement chemin maximal | preuve Lean | testé vs oracle + `crosscheck_real_dict.py` (longueurs 4–6 exhaustives) ; **prouvé (Lean)** (`optimal`, `optimal_longest`) |
| R18 | Départage D4 (mot final le plus court, puis tuple minimal) | test + preuve Lean | testé vs oracle ; **prouvé (Lean)** (`Better`, `Ge`, `best_dominates`) |
| R19 | Suffisance de l'état réduit pour la mémoïsation | preuve Lean + test | **prouvé (Lean)** : la DP à état réduit `bestDP` = `best` (`bestDP_eq_best`, invariant `SegInv`) ; la mémoïsation Python est testée vs oracle |
| R20 | Budgets de l'implémentation et résultats tronqués | non couvert (documenté dans l'audit) | aucun budget dans le calcul ; `--arbre` signale sa troncature (testée en CLI) ; **non couvert par Lean** |
| R21 | Correspondance entre l'implémentation Python et cette spécification | Niveau A renforcé : algorithme prouvé, code audité+testé | **algorithme prouvé** (`bestDP_eq_best`, `optimal_spec`) ; **code Python testé exhaustivement** sur le petit domaine (~570 000 cas) + audit ligne à ligne ; **aucune preuve machine sur CPython** |
| R22 | Conformité de `mots_v1.py` au départage D4 | test | divergence démontrée (`tests/find_counterexample_v1.py`), non corrigée dans l'archive |
| R23 | Déterminisme et reproductibilité des sorties | test | testé (tri des successeurs, mémoïsation, `PYTHONHASHSEED` variable en CLI) ; **non prouvé** sur CPython |
| R24 | Complexité et performance | non couvert (hors spécification) | coût observé documenté (`scan_all_words.py`) ; **non prouvé** |

---

## 10. Version figée pour la certification (v2, 2026-12-14)

Les sections 1 à 9 ci-dessus décrivent le problème et l'état au 13/12/2026.
La présente section **fige** les interprétations laissées ouvertes, sur
décision explicite du demandeur dans le cadre de la mission de certification
(phases 1 à 11). En cas de contradiction avec les sections précédentes sur
les points ci-dessous, cette section prévaut ; elle ne modifie ni les règles
du jeu (§4) ni la définition d'optimalité (§6.1).

1. **D4 figé.** Parmi les chemins de longueur maximale, on retient celui dont
   le mot final est le plus court ; à égalité, le **plus petit tuple**
   l'emporte (ordre lexicographique croissant). C'est l'interprétation déjà
   codée partout (`Better`/`Ge` en Lean, `_meilleure_de` en Python).
2. **Domaine certifié.** `m ≥ 1` entier ; `D` fini, `D ⊆ Σ*`,
   `∀ w ∈ D, |w| ≥ m` ; départ `s ∈ Σ*` avec `|s| ≥ m`. Hors domaine
   (`|s| < m`, ou normalisation indéfinie) : **aucune suite n'est revendiquée** ;
   les deux CLI affichent un message « hors domaine » / d'erreur sans prétendre
   à un résultat. La garde `|s| ≥ m` fait partie du contrat d'interface
   (§4 ci-dessous) tant qu'elle n'est pas dans le modèle ; l'équivalence
   modèle ↔ cette définition d'admissibilité sous `|s| ≥ m` est prouvée en
   Lean (`SpecPath`, `reach_iff_specPath`).
3. **Alphabet et fermetures.** `Σ = {a,…,z}`. Les opérations et `Step`
   préservent `Σ*` vers `Σ*` dès que la source est dans `Σ*` et la cible
   dans un dictionnaire inclus dans `Σ*` (prouvé en Lean : `SigmaWord`,
   `Reach.sigmaWord`). L'ordre sur `Σ` est l'ordre des points de code
   (`'a' < 'b' < … < 'z'`, `Char.val`) ; l'ordre lexicographique sur les mots
   est celui des listes de caractères (le préfixe propre est le plus petit),
   et l'ordre sur les tuples est le produit lexicographique — coïncide avec
   `List`/`Char` de Lean restreints à `Σ` (prouvé : `sigma_lex_iff`).
4. **Normalisation.** `ν` est la fonction partielle du §2.1 (minuscules,
   NFD, retrait des `Mn`, échec si un caractère survit hors `Σ`). Du côté
   Python, l'échec est réalisé par les filtres `isascii()/isalpha()` après
   `normaliser` : pour le mot de départ c'est une erreur (code 2) ; pour les
   lignes du dictionnaire, les entrées non conformes sont **exclues**
   (sémantique du chargeur figée, y compris `errors="replace"`). La version
   Unicode de l'interpréteur Python fait partie des paramètres de
   reproductibilité (dossier de certification) ; elle n'est pas formalisable
   en Lean de façon raisonnable et reste un point testé + documenté.
   Du côté Lean, l'exécutable exige des entrées déjà normalisées : tout mot
   du fichier ou le mot de départ contenant un caractère hors `a-z` est
   rejeté/exclu par le chargeur (contrat vérifié par tests de bout en bout).

   *Précision Phase 5 (comportements figés et testés).* Caractères acceptés
   au sortir de `ν` : exactement `a-z`. La casse est abaissée par
   `str.lower()` **avant** NFD (donc `İ` U+0130 → `i` + point combinant
   `Mn` retiré → `i` ; `É` → `e`). Les formes précomposées et combinantes
   sont équivalentes (`e` + U+0301 → `e`) ; une entrée composée uniquement
   de marques `Mn` se normalise en chaîne vide (erreur code 2 pour le
   départ). Ne sont **pas** translittérés (NFD canonique, pas de
   compatibilité) : `œ`, `æ`, `ß`, `ﬁ` — ils font échouer `ν`. Les espaces
   internes survivent à `ν` et font échouer le filtre (départ) ou excluent
   la ligne (dictionnaire) ; seuls les espaces de bord sont retirés. Un BOM
   UTF-8 en tête de dictionnaire n'est pas retiré : la première ligne est
   exclue (le dictionnaire fourni n'a pas de BOM — intégrité vérifiée par
   `tests/test_dictionnaire_reel.py` : SHA-256 épinglé, format trié/unique/
   `a-z`/longueur ≥ 2). Versions Unicode de référence : **13.0.0**
   (CPython 3.10.11, développement local) et **15.0.0** (CPython 3.12, CI) —
   un test de garde (`test_version_unicode_figee`) échoue si l'interpréteur
   diverge sans mise à jour de ce document. Le contrat de parsing « lignes
   déjà normalisées → `Finset` inclus dans `Σ*`, mots `≥ m`, doublons
   fusionnés » est formalisé en Lean (`parseDict`, `mem_parseDict`,
   `parseDict_subset_sigma`, `parseDict_length_ge`, prédicat calculable
   `isSigmaWordB`/`isSigmaWordB_eq_true`) et le corollaire groupé
   domaine+alphabet est `optimal_spec_sigma` ; `ν` elle-même reste testée.
5. **Dictionnaire réel.** `D_2 = mots_fr.txt`, figé par SHA-256
   (`910e5e381b81ea272286a0c7c9101e48dcfa85190ac1ff308397f00231b77beb`,
   85 574 mots, format vérifié par test : un mot par ligne, triés, uniques,
   `a-z`, longueur ≥ 2 ; source Lexique 3.83 via
   `tools/build_dictionnaire.py`, épinglée par SHA-256 du TSV source
   (`637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b`,
   25 850 780 octets) : la reconstruction depuis cette source, contrôlée
   par le script avant tout calcul, redonne exactement le produit figé
   ci-dessus — seul le produit est distribué, la source ne l'est pas). Toute autre valeur de `m` au chargement filtre `D_2` à
   `|w| ≥ m` (Python) — le modèle Lean, lui, reçoit un `Finset` quelconque
   et applique `m` dans `Step` ; les deux lectures coïncident sur les suites.
6. **Variante stricte.** `--strict` exige `s ∈ D` ; sinon erreur de code 2
   sans suite revendiquée. Côté modèle, un chemin strictement admissible
   (conditions du §5 avec `s ∈ D` dès le premier mot) est un chemin
   admissible ordinaire : l'optimum ordinaire sous `s ∈ D` est donc aussi
   l'optimum strict (prouvé : `optimal_strict`).
7. **Unicité.** Le résultat retenu est **unique** (proposition du §6.2 ;
   prouvée en Lean : `eq_best_of_dominates`, conséquence de la trichotomie
   et de la domination double).
8. **`--arbre`.** Affichage énumératif non certifié : au plus `--plafond`
   suites (défaut 50, doit être `≥ 0`), exploration bornée par un budget de
   nœuds (200 000) ; toute troncature est **signalée** (« ATTENTION :
   liste tronquée ») et aucune complétude n'est revendiquée dans ce mode.
   Le calcul d'optimum, lui, n'a ni plafond ni budget.
9. **Ressources.** La correction/optimalité sont revendiquées pour tout
   `D` fini du domaine, sans borne de temps : les deux recherches sont
   exponentielles en pire cas. La profondeur de récursion Python est bornée
   par la longueur maximale d'un chemin (`≤ |D| + 1`) ; la CLI relève la
   limite de récursion (plafonnée à 20 000 frames, au-delà `RecursionError`)
   et exécute la recherche dans un fil à grande pile (128 Mio si le système
   l'accepte). Hors contraintes de ressources matérielles, le comportement
   exigé est un échec **bruyant** (exception/code non nul), jamais une suite
   fausse présentée comme valide.
10. **Contrat d'interface (codes de sortie).** `0` : succès, y compris le
    cas « mot hors domaine » signalé à l'écran. `2` : entrée invalide
    (argument invalide ou manquant, `--min < 1`, `--plafond < 0`, mot hors
    `a-z` après normalisation, dictionnaire introuvable/vide ou illisible,
    `--strict` non satisfait). `3` : échec du contrôle interne d'admissibilité
    (ne doit jamais arriver ; s'il arrive, aucune suite n'est présentée).
     Python (historiquement 1/2) et Lean (`mots_verifie`) sont alignés sur ce
     contrat. Résolution du dictionnaire Python sans `--dico`, dans l'ordre :
     `mots_fr.txt`, `words.txt`, `dico.txt`, chacun cherché d'abord à côté du
     script puis dans le répertoire courant. **Précedence des validations**
     (figée en Phase 6, identique dans les deux CLI) : les validations sur
     les seuls arguments priment sur l'accès au fichier — argument manquant,
     `--min < 1`, `--plafond < 0`, mot hors `a-z` (code 2), puis hors domaine
     (code 0 signalé), **avant** toute résolution/chargement du dictionnaire ;
     les erreurs de dictionnaire (code 2) et `--strict` (code 2) viennent
     ensuite. Conséquence : mot hors domaine + dictionnaire manquant → 0.
11. **Mode certifié `--certifie` (Python).** Le calcul est délégué au binaire
    natif `mots_verifie` (moteur Lean prouvé `best`) sur le dictionnaire
    complet résolu ci-dessus — aucune clôture calculée en Python n'intervient.
    La suite reçue est revérifiée dans Python (`verifier_suite`) et doit être
    **identique** à celle de la DP Python : moteur indisponible → code 2 ;
    moteur en échec, suite inadmissible ou désaccord → code 3, et aucune
    suite n'est présentée comme certifiée. `--certifie` est incompatible avec
    `--arbre` (code 2). Hors domaine, le comportement du point 10 s'applique
    sans délégation (aucun optimum de spécification n'existe). Le chemin
    par défaut (DP Python) reste le chemin rapide **non certifié** au premier
    degré ; l'architecture est documentée dans
    `docs/architecture-correspondance.md`.
12. **Authentification optionnelle (plan de certification de bout en bout,
    Phases 3–4).** `--dico-sha256 HEX` : le dictionnaire est lu une seule
    fois en mémoire, son SHA-256 est comparé à `HEX` (64 chiffres
    hexadécimaux ; forme invalide → code 2 en validation pure), puis il
    est parsé depuis ces mêmes octets — la divergence donne le code 2
    sans aucune suite présentée, et il n'y a pas de fenêtre entre le
    contrôle et le parsing. `--moteur-sha256 HEX` (exige `--certifie`,
    sinon code 2) : le SHA-256 du binaire moteur effectivement choisi
    est vérifié **avant exécution** ; divergence ou binaire illisible →
    code 2, rien n'est exécuté. Sans épinglage, le comportement des
    points 10–11 est inchangé. Le parseur de la sortie du moteur est
    strict : numérotation contiguë dès 1, mots en `a-z` uniquement ;
    toute autre forme est traitée comme un échec du moteur (code 3,
    point 11). Les valeurs à épingler sont celles du manifeste de
    release (`tools/release_manifest.py`).
