# Analyse algorithmique de `archive/mots_v1.py`

Ce document répond au Jalon 5 (analyse algorithmique) et prépare le Jalon 3 (algorithme exact de référence) décrits dans `plan_verification_formelle_mots.md`. Il analyse **uniquement** `archive/mots_v1.py` (version figée, non modifiée). Le fichier `mots.py` à la racine est hors périmètre.

Les affirmations factuelles sont étayées soit par lecture du code, soit par un script exécutable (`tests/find_counterexample_v1.py`). Aucune affirmation de correction/optimalité globale n'est déduite des seuls tests.

---

## 1. Ce que fait `archive/mots_v1.py`

### 1.1 Modèle de données

- `Jeu` encapsule un dictionnaire (`set` de mots normalisés) et une longueur minimale.
- `_memo : dict[str, list[str]]` mémorise, pour un mot, la « meilleure suite » déjà calculée depuis ce mot.
- `_visites` compte les appels `meilleure_suite` non servis par le cache.

### 1.2 `_chemins_interversion(self, mot, budget=20000)`

But : énumérer les mots atteignables depuis `mot` par **échanges successifs** (interversions de deux lettres), en conservant pour chaque anagramme atteint un chemin d'échanges.

Mécanisme (lecture du code) :

1. `chemins = {mot: [mot]}` : table « meilleur chemin connu vers cet anagramme ».
2. `reste = [budget]` : compteur mutable partagé (liste d'un entier).
3. DFS récursif `explorer(courant, chemin)` :
   - si `reste[0] <= 0` : retour immédiat (troncature).
   - pour chaque `voisin` dans `self.par_interversion(courant)` (voisins d'interversion directe, dans le dictionnaire) :
     - si `voisin in chemin` : on ignore (pas de retour arrière dans le chemin courant).
     - sinon on forme `nouveau = chemin + [voisin]`.
     - **si `len(nouveau) > len(chemins.get(voisin) or [])`** (strictement plus long) :
       - on enregistre `chemins[voisin] = nouveau` ;
       - on décrémente `reste[0]` ;
       - on appelle `explorer(voisin, nouveau)`.
     - **sinon** : on ne met pas à jour et on **ne récuse pas**.

Propriétés observables :

- La recherche est un DFS sur le graphe des interversions (arêtes entre anagrammes du dictionnaire différant par une transposition de deux positions).
- Un seul chemin est conservé par anagramme (`chemins[voisin]`).
- La récursion n'a lieu que lors d'une amélioration stricte de la longueur du chemin vers cet anagramme. Cela écarte les chemins de longueur égale ou inférieure.
- Le budget borne le nombre d'« améliorations enregistrées » (décrémenté seulement quand on stocke un chemin plus long), pas le nombre d'arêtes explorées. Il n'y a aucune garantie d'exhaustivité quand le budget est atteint.
- L'ordre d'exploration dépend de l'ordre des voisins renvoyés par `par_interversion` (ordre des paires `(i, j)`, `i < j`).

### 1.3 `meilleure_suite(self, mot)`

- Si `mot` est dans `_memo`, renvoie la valeur mémorisée.
- Sinon initialise `meilleure = [mot]`.
- Pour chaque `(atteint, chemin)` dans `_chemins_interversion(mot).items()` :
  - si `chemin` est meilleur que `meilleure` (clé `(longueur, -len(dernier), tuple(suite))`), on le prend ;
  - pour chaque `suivant` dans `par_suppression(atteint)` :
    - si `suivant in chemin` : continue (garde anti-boucle locale) ;
    - candidat = `chemin + self.meilleure_suite(suivant)` ;
    - garde le meilleur candidat.
- Stocke `meilleure` dans `_memo[mot]` et le renvoie.

Observation structurelle importante : une interversion conserve la longueur du mot ; une suppression produit un mot de longueur strictement inférieure. Donc toute suite admissible est une alternance « bloc d'interversions dans une classe d'anagrammes de longueur L » puis « suppression vers L-1 » puis etc.

### 1.4 `_cle` et départ hors dictionnaire

- `_cle` départage par longueur décroissante, puis mot final plus court, puis ordre lexicographique du tuple (déterministe).
- Le départ peut être hors dictionnaire (le code l'affiche, mais ne l'interdit pas) ; les mots suivants doivent appartenir au dictionnaire.

---

## 2. Question centrale 1 — la mémoïsation `_memo[mot]` (clé = mot seul) est-elle saine ?

### Réponse : saine pour l'absence de répétition ET pour l'optimalité du suffixe (sous les règles du problème), mais insuffisante comme argument de preuve formelle.

**Argument (structurel).**

1. **Monotonie de la longueur.** Une interversion conserve `len(mot)`. Une suppression produit un mot de longueur `len(mot) - 1`. Il n'existe aucune opération qui augmente la longueur. Par conséquent, une fois une suppression effectuée depuis un mot de longueur `L`, tous les mots du suffixe ont une longueur `<= L-1`.

2. **Isolation des classes d'anagrammes.** Une interversion conserve le multiensemble de lettres (c'est une permutation). Deux mots reliés par interversions ont donc même longueur et mêmes lettres. Une suppression change le multiensemble et diminue la longueur. On ne peut donc jamais revenir à une classe d'anagrammes de longueur `>= L` après l'avoir quittée vers `L-1`.

3. **Conséquence sur les revisites.** Le chemin passé à `meilleure_suite(mot)` (via le préfixe `chemin` d'anagrammes de longueur `L`) ne contient que des mots de longueur `L`. La valeur `meilleure_suite(suivant)` (où `suivant` est de longueur `L-1`) ne peut contenir que des mots de longueur `<= L-1`. L'intersection est donc vide. De plus, un même mot de longueur `< L` ne peut pas réapparaître plus bas pour la même raison (chaque suppression descend strictement).

4. **Conséquence sur l'optimalité du suffixe (optimalité de sous-structure).** Le meilleur suffixe admissible depuis `suivant` ne dépend d'aucun mot de longueur `>= L` (ils sont inatteignables). Il ne dépend pas non plus des mots de longueur `< L` déjà visités au-dessus, car il n'y en a pas. Donc le contexte du caller n'impose aucune contrainte sur le suffixe : la mémoïsation par mot seul ne perd pas d'information pertinente pour le suffixe optimal.

**Conclusion explicite :**

- **Saine pour l'absence de répétition** : un mot ne peut pas être réutilisé, car les longueurs décroissent strictement aux suppressions et les revisites intra-classe sont bloquées par le test `voisin in chemin` / `suivant in chemin`.
- **Saine pour l'optimalité du suffixe en principe** (la sous-structure est valide) : le contexte « mots déjà visités » au-dessus n'a aucune intersection possible avec un suffixe.
- **Mais cela ne rend pas `meilleure_suite` correcte/optimale pour autant** : l'optimalité globale échoue pour une autre raison, interne à l'exploration de la classe d'anagrammes (voir question 2). La mémoïsation par mot seul n'est pas la cause du contre-exemple trouvé.

*Remarque de portée :* cet argument repose sur la propriété « suppression => longueur -1 stricte » des règles du jeu. Il vaut pour cette spécification ; il serait faux si une opération conservant la longueur permettait de changer de classe ou si une opération remontait en longueur.

---

## 3. Question centrale 2 — garder le plus long chemin vers chaque anagramme peut-il empêcher une continuation meilleure ?

### Réponse : OUI. Contre-exemple trouvé (exécutable).

Le mécanisme fautif est dans `_chemins_interversion` : il ne conserve qu'**un** chemin par anagramme et ne récuse que si le nouveau chemin est **strictement plus long**. Or un chemin plus court (ou de même longueur) vers le même anagramme peut laisser davantage d'anagrammes non visités, ouvrant une continuation par interversions puis suppression meilleure.

### Contre-exemple minimal (observé, reproductible)

- Dictionnaire : `{aabc, abac, baac, baca}` (4 mots, une seule classe d'anagrammes, longueur 4).
- `longueur_min = 1`
- Départ : `abac`

Résultat v1 (`Jeu.meilleure_suite`) :

```text
['abac', 'baac', 'baca']   (longueur 3)
```

Chemin optimal (oracle exhaustif indépendant, DFS sur tous les chemins simples) :

```text
['abac', 'aabc', 'baac', 'baca']   (longueur 4)
```

Les deux chemins sont admissibles (vérifiés par le script : appartenance au dictionnaire, transitions valides par interversion, aucun doublon, longueur minimale respectée). L'écart est de +1 mot en faveur de l'oracle.

### Trace du contre-exemple (vérification manuelle)

Mots = {aabc, abac, baac, baca}. Voisins par interversion :

- `abac` (a,b,a,c) : swap(0,1) → `baac`, swap(1,2) → `aabc` (les autres donnent des mots hors dictionnaire).
- `aabc` (a,a,b,c) : swap(1,2) → `abac`, swap(0,2) → `baac`.
- `baac` (b,a,a,c) : swap(0,1) → `abac`, swap(0,2) → `aabc`, swap(2,3) → `baca`.
- `baca` (b,a,c,a) : swap(2,3) → `baac`.

Exploration DFS de v1 (ordre des voisins = ordre des paires i<j) :

1. `abac`, chemin `[abac]`.
2. Voisin `baac` : nouveau `[abac, baac]` (len 2) > aucun → enregistré, récursion.
3. Depuis `baac` : voisin `aabc` libre → `[abac, baac, aabc]` (len 3) enregistré, récursion ; depuis `aabc` tout est visité, retour.
4. Depuis `baac` : voisin `baca` libre → `[abac, baac, baca]` (len 3) enregistré, récursion ; depuis `baca` seul voisin `baac` déjà visité, retour.
5. Retour à `abac` : voisin `aabc` libre mais nouveau chemin `[abac, aabc]` a longueur 2, et `chemins['aabc']` vaut déjà un chemin de longueur 3 → **2 > 3 est faux : pas de mise à jour, pas de récursion**.

C'est précisément là que le chemin optimal est perdu. Le chemin `[abac, aabc]` (len 2, « moins bon » pour atteindre `aabc`) permet pourtant ensuite `baac` puis `baca` (car `baac` et `baca` ne sont pas encore visités), donnant `[abac, aabc, baac, baca]` (len 4). Le chemin mémorisé vers `aabc` (len 3) avait déjà consommé `baac`, ce qui bloque `baca` (seul voisin = `baac`).

**Cause racine :** l'optimalité locale (« chemin le plus long pour atteindre cet anagramme ») n'implique pas l'optimalité globale (« laisser le plus de possibilités de continuation »). Pour un problème de plus long chemin simple dans un graphe (ici la classe d'anagrammes), le sous-problème dépend de l'ensemble des sommets visités, pas seulement du sommet courant.

Ce contre-exemple est figé et asserté dans `tests/find_counterexample_v1.py` (fonction `check_known_counterexamples`).

---

## 4. Question centrale 3 — le budget peut-il tronquer et faire retourner un résultat non optimal présenté comme optimal ?

### Réponse : OUI (en théorie générale). Sur le dictionnaire réel fourni, le risque pratique est faible, mais la garantie est absente.

- `_chemins_interversion` prend `budget=20000` et retourne dès que `reste[0] <= 0`. L'exploration est alors **incomplète** : des anagrammes atteignables peuvent ne jamais être découverts, ou être découverts avec un chemin sous-optimal faute d'alternatives explorées.
- `meilleure_suite` ne connaît pas l'état « budget épuisé ». Elle renvoie simplement la meilleure suite trouvée parmi ce qui a été exploré.
- `main()` affiche « Resultat : ... » sans avertissement de troncature.

Conséquences par propriété :

| Propriété | Statut en cas de budget épuisé |
|---|---|
| Correction (chemin admissible, pas de répétition, transitions valides) | **Préservée** : les chemins construits ne contiennent que des transitions réellement vérifiées et des tests d'appartenance au chemin. |
| Terminaison | **Préservée** (le budget force justement l'arrêt). |
| Optimalité | **Non garantie**. Un résultat tronqué peut être strictement sous-optimal tout en étant présenté comme le résultat. |
| Performance | **Bornée** par le budget (mais le budget borne les « enregistrements », pas exactement le nombre total de voisins testés). |

**Contexte chiffré (dictionnaire réel).** La taille maximale d'une classe d'anagrammes est 9 (statistiques fournies). Le nombre total de chemins simples dans un graphe complet de 9 sommets est au plus `sum_{k=0}^{8} P(9, k+1)` (ordre ~10^6 dans le pire pire cas théorique), mais le graphe réel des interversions est bien plus creux et le DFS de v1 est en plus élagué par la condition « strictement plus long ». Pour des classes de taille <= 9, le budget de 20000 est très probablement suffisant en pratique. En revanche, ce n'est pas une preuve : sur un dictionnaire artificiel avec de grandes classes d'anagrammes, le budget peut tronquer.

**Autre budget :** `toutes_les_suites` (option `--arbre`) utilise `BUDGET_ARBRE = 200000` et un plafond de suites ; là aussi la troncature est explicite dans l'affichage (« liste tronquee ») — ce qui est plus honnête, mais reste une recherche non exhaustive.

---

## 5. Synthèse : correction, terminaison, optimalité, performance

| Propriété | Verdict pour `archive/mots_v1.py` | Justification courte |
|---|---|---|
| Correction (chemin admissible) | **Plausible mais non prouvée formellement** ; aucun contre-exemple de chemin invalide observé. | Les transitions sont vérifiées (`par_interversion`/`par_suppression`), les répétitions sont gardées (`voisin in chemin`, `suivant in chemin`, et l'argument de longueur). |
| Absence de répétition | **Saine structurellement** (argument de monotonie de longueur) ; non prouvée formellement. | Une suppression descend strictement de longueur ; une interversion reste dans la même classe ; le suffixe ne peut jamais recouper le préfixe. |
| Terminaison | **Oui sur dictionnaire fini** (sous réserve pratique du budget qui force l'arrêt). | Le graphe des états pertinents est fini (mots du dictionnaire fini). La récursion `meilleure_suite` descend strictement en longueur. `_chemins_interversion` explore des chemins simples dans une classe finie et est bornée par budget. |
| Optimalité (longueur maximale) | **NON garantie**. **Contre-exemple trouvé.** | Élagage intra-classe « garder un seul chemin par anagramme, seulement si strictement plus long » élimine des continuations optimales (voir section 3). Le budget peut en plus tronquer (section 4). |
| Performance | **Raisonnable en pratique sur le dictionnaire réel** ; non bornée polynomialement en général. | Classes d'anagrammes de taille max 9 => espace intra-classe minuscule. Mémoïsation par mot évite de recalculer les suffixes. Mais nombre de chemins simples dans une classe est factoriel en taille de classe. |

Distinction importante : les tests (y compris le script de contre-exemple) constituent une **validation empirique** sur petits cas. Ils peuvent réfuter l'optimalité (ce qu'ils font) mais ne peuvent pas prouver la correction pour toutes les entrées.

---

## 6. Algorithme exact de référence (pour le Jalon 3)

### 6.1 Idée

Le bug de v1 vient du fait que le choix intra-classe est fait sans connaître l'ensemble des anagrammes déjà visités. L'état correct pour un plus long chemin simple dans la classe d'anagrammes courante doit inclure cet ensemble.

### 6.2 État

On définit un état de recherche par :

```text
( mot_courant , V )
```

où :

- `mot_courant` est un mot du dictionnaire (ou le départ autorisé par la spec) ;
- `V` est l'ensemble des mots **déjà visités dans la classe d'anagrammes courante** de `mot_courant`.

`V` est un sous-ensemble de `C(mot_courant) ∩ D`, où `C(w)` est la classe d'anagrammes de `w` (mots de même multiensemble de lettres) et `D` le dictionnaire.

On n'a pas besoin d'inclure les mots des classes de longueur différente dans `V` : par monotonie stricte de la longueur (suppression = -1), ils sont inatteignables. C'est exactement le point qui rend la mémoïsation par mot seule saine pour le suffixe, et qui rend l'état intra-classe suffisant.

### 6.3 Transitions admissibles depuis `(w, V)`

- **Interversion** : vers `(w', V ∪ {w'})` si `w'` est obtenu par échange de deux positions de `w`, `w' ∈ D`, `w' ∉ V`. (Même classe, même longueur.)
- **Suppression** : vers `(w', {w'})` si `w'` est obtenu en retirant une lettre de `w`, `w' ∈ D`, `len(w') >= min_len`. (Nouvelle classe, longueur -1 ; l'ensemble visité repart à {w'} car les classes précédentes sont inatteignables.)

Le chemin complet est la concaténation des mots visités dans l'ordre. L'absence de répétition globale découle de : pas de répétition dans `V` (par construction) + impossibilité de revisiter une longueur supérieure (par monotonie).

### 6.4 Pourquoi cet état suffit (exactitude / DP)

- La seule source de dépendance au passé est l'ensemble des mots déjà utilisés **dans la classe courante** : une interversion ne peut pas revisiter un mot de `V`, et un mot hors classe courante ne sera jamais revu.
- Après une suppression, le passé intra-classe est sans effet (classe inatteignable). Le suffixe optimal depuis `(w', {w'})` ne dépend donc que de `w'` et du dictionnaire. C'est ce qui autorise une mémoïsation par `w'` pour le suffixe post-suppression (cohérent avec Q1).
- Pour la phase intra-classe, la fonction de valeur est :

```text
F(w, V) = max( 1 + max_{w' voisin interversion de w, w' ∉ V} F(w', V ∪ {w'}),
                1 + max_{w' suppression de w, w' ∈ D} G(w') )
```

avec `G(w')` la longueur optimale d'un suffixe admissible démarrant à `w'` (nouvelle classe, état `{w'}`), et convention max vide = 0. La récursion intra-classe porte sur `(w, V)` avec `V` qui grandit ; la récursion inter-classe porte sur `len(w')` qui diminue.

### 6.5 Mesure de terminaison

On utilise l'ordre lexicographique sur `N × N` (bien fondé) avec la mesure :

```text
mu(w, V) = ( len(w) , |C_D(w)| - |V| )
```

où `C_D(w) = C(w) ∩ D` est la classe d'anagrammes de `w` dans le dictionnaire.

- Une **suppression** donne `len(w') = len(w) - 1`, donc la première composante diminue strictement.
- Une **interversion** donne `len(w') = len(w)` mais `V' = V ∪ {w'}` avec `w' ∉ V`, donc `|V'| = |V| + 1` et la seconde composante `|C_D(w)| - |V|` diminue strictement.

Dans les deux cas `mu` décroît strictement dans un ordre bien fondé, donc l'exploration termine.

(Alternative équivalente : récurrence sur la longueur pour les suppressions, et sur le nombre d'anagrammes non visités pour les interversions.)

### 6.6 Borne de complexité (ordre de grandeur)

Pour une classe d'anagrammes `C` de taille `n = |C|` (mots du dictionnaire dans cette classe) :

- nombre d'états intra-classe `(w, V)` avec `w ∈ V ⊆ C` : `n * 2^(n-1)` au pire (choisir un sous-ensemble contenant `w`) ; borne supérieure simple : `n * 2^n`.
- nombre de transitions d'interversion par état : au plus `n` (au plus `n-1` voisins dans la classe) ; coût d'énumération dominé par `O(n * 2^n * poly(n))` par classe dans le pire cas naïf.
- nombre de suppressions testables depuis un mot de longueur `L` : `L` positions (linéaire).

Total sur toutes les classes :

```text
États intra-classe (borne) <= Σ_C |C| * 2^|C|
```

Évaluation numérique avec les statistiques réelles fournies (75 959 classes, max 9) :

| taille classe `|C|` | nb classes | `|C| * 2^|C|` par classe | contribution |
|---:|---:|---:|---:|
| 1 | 68 685 | 2 | 137 370 |
| 2 | 5 631 | 8 | 45 048 |
| 3 | 1 143 | 24 | 27 432 |
| 4 | 365 | 64 | 23 360 |
| 5 | 93 | 160 | 14 880 |
| 6 | 24 | 384 | 9 216 |
| 7 | 16 | 896 | 14 336 |
| 8 | 1 | 2 048 | 2 048 |
| 9 | 1 | 4 608 | 4 608 |
| **Total** | **75 959** |  | **278 298** |

Ordre de grandeur : **~2,8 × 10^5 termes état×classe** (borne supérieure grossière `Σ |C|·2^|C|`), soit **~1,8 × 10^5 états** si l'on compte `Σ 2^|C|` par classe (sans le facteur `|C|` du point d'entrée). Dans tous les cas, c'est de l'ordre de quelques centaines de milliers d'unités de travail — très petit pour une machine moderne, et négligeable devant une exploration naïve sans mémoïsation.

Ce calcul confirme que l'algorithme exact par programmation dynamique sur l'état `(mot, V)` est **praticable sur le dictionnaire réel** (la petite taille maximale des classes, 9, est la propriété décisive).

Pour comparaison, v1 évite ce coût en ne gardant qu'un chemin par anagramme (heuristique/élagage incorrect pour l'optimalité) mais reste linéaire en pratique pour la même raison structurelle.

### 6.7 Forme d'implémentation recommandée (référence)

- Pré-calculer les classes d'anagrammes du dictionnaire (clé = signature triée des lettres).
- Pré-calculer les voisins d'interversion à l'intérieur de chaque classe.
- Définir `best_suffix(w)` (mémoïsé par `w`) qui retourne le plus long chemin admissible démarrant à `w` :
  - explorer par DFS/DP sur l'état `(w, V)` à l'intérieur de la classe de `w` (tous les `V` pertinents), en considérant à chaque état les suppressions possibles depuis `w` vers `best_suffix(w')` ;
  - mémoïser `F(w,V)` si l'on veut éviter les recomputaisons intra-classe (optionnel vu la borne), ou au minimum mémoïser `G(w) = best_suffix(w)` par mot.
- Ne jamais utiliser de budget tronquant si l'on revendique l'optimalité.

Cette description est un algorithme de référence (Jalon 3). Elle n'est pas, en tant que telle, une preuve formelle Lean : la preuve demande de formaliser les définitions ci-dessus et de montrer correction + terminaison + optimalité dans l'assistant de preuve. C'est ce qui a été fait pour l'algorithme exhaustif de référence dans `lean/` (voir `docs/lean.md`) ; la DP Python n'est pas certifiée par cette preuve.

---

## 7. Limites

- **Pas de preuve formelle dans ce document.** Aucune preuve Lean/Dafny n'est produite ici ; les arguments sont des raisonnements mathématiques informels et des observations de code. La formalisation vérifiée de l'algorithme exhaustif de référence vit dans `lean/` (voir `docs/lean.md`).
- **Validation empirique limitée.** Le script `tests/find_counterexample_v1.py` teste ~97 000 cas (64 333 aléatoires + 32 819 structurés) sur de petits dictionnaires (alphabets de 3-4 lettres, mots de longueur 2-4, dictionnaires de <= ~18 mots, quelques classes de permutations). L'absence de contre-exemple sur d'autres classes de cas n'est pas établie. La présence du contre-exemple, elle, est certaine et reproductible.
- **Dictionnaire fini.** L'argument de terminaison et la borne de complexité supposent un dictionnaire fini connu. La borne numérique utilise les statistiques du `mots_fr.txt` fourni (85 574 mots, Lexique 3.83 filtré).
- **Spécification non gelée.** L'audit complet des règles (statut du départ hors dictionnaire, normalisation accents, longueur minimale, politique sur les doublons de graphies) relève du Jalon 0 / document de spécification. Ce document reprend les règles observées dans v1.
- **Mémoire.** Une DP exhaustive par état `(w,V)` est négligeable ici (classes <= 9). Elle deviendrait coûteuse si des classes d'anagrammes étaient beaucoup plus grandes (croissance en `2^|C|`).
- **Pas de modification de v1.** `archive/mots_v1.py` n'a pas été modifié. Le correctif relève d'une version ultérieure (`mots.py`), hors de ce livrable.

---

## 8. Références de livrables

- Analyse : ce fichier (`docs/algorithm-analysis.md`).
- Script de recherche de contre-exemples : `tests/find_counterexample_v1.py` (autonome, graine fixe, exécutable avec `python tests/find_counterexample_v1.py`).
- Version analysée (non modifiée) : `archive/mots_v1.py`.
- Plan : `C:\Users\skull\Downloads\plan_verification_formelle_mots.md` (Jalons 0, 3, 5).
