# Audit de comportement — `archive/mots_v1.py`

**Objet.** Décrire les règles *réellement* codées par la version archivée du programme, repérer les écarts possibles avec l'objectif annoncé, et lister les ambiguïtés à faire trancher. Cet audit ne modifie ni le programme ni le dictionnaire.

| Élément | Valeur |
|---|---|
| Fichier audité | `archive/mots_v1.py` (lecture intégrale, 334 lignes) |
| SHA-256 du fichier | `662ECA661A5BCCABC3D9A02F9E77BD1A5822AD9DB8356A7A24D22AFF5D829753` |
| Dictionnaire examiné | `archive/mots_fr_v1.txt` |
| SHA-256 du dictionnaire | `39FFC37EE8DE8FD3935019E1DDB00B1491AB24F4ACB7B8CB6C94DBC3A9C132BC` |
| Environnement | Windows, Python 3.10.11 |
| Hors périmètre | `mots.py` à la racine (réécrit indépendamment), `mots_fr.txt` à la racine (85 574 mots, autre dictionnaire), `README.md`, `docs/trust-boundary.md` |

**Avertissement de méthode.** Cet audit combine une lecture statique du code et quelques exécutions ponctuelles sur de petits dictionnaires. Ces exécutions sont des observations, **pas des preuves** : elles ne disent rien des propriétés générales ni de toutes les entrées. Aucun test fourni ici ne démontre l'optimalité, la correction ou la terminaison pour tout dictionnaire fini.

---

## 1. Résumé exécutif

1. Le programme normalise en minuscules sans accents (NFD + suppression des marques combinantes), puis ne retient dans le dictionnaire que les mots ASCII alphabétiques d'au moins `--min` lettres (2 par défaut).
2. Les deux transitions sont bien « supprimer exactement une lettre » et « échanger deux positions distinctes », la cible devant appartenir au dictionnaire. L'échange de deux lettres identiques est explicitement écarté.
3. Le mot de départ n'a pas besoin d'appartenir au dictionnaire, mais le programme s'arrête **avant toute recherche** dès que `len(mot) <= --min`. À la longueur minimale exacte, cela supprime à tort les interversions possibles (défaut fonctionnel constaté, voir §4.1).
4. Le critère de comparaison réel est : longueur maximale, puis mot final le plus court, puis **tuple lexicographiquement le plus grand** (le code maximise `tuple(suite)`). La décision D4 demande une suite « lexicographiquement croissante » ; la direction exacte doit être confirmée, car le code fait l'inverse d'un « plus petit tuple ».
5. La recherche `meilleure_suite` n'est pas un simple glouton : elle décompose tout chemin en phases d'interversions (à longueur constante) suivies d'une suppression, et récurse. Sur 400 petites instances aléatoires comparées à un oracle exhaustif, aucune divergence de longueur ni aucun doublon n'a été observé. Ce n'est pas une preuve — et une recherche ciblée a depuis trouvé un contre-exemple (§4.9).
6. Deux budgets silencieux existent : 20 000 enregistrements par appel de `_chemins_interversion` et 200 000 nœuds pour `toutes_les_suites`. Sur le dictionnaire v1, le premier ne se déclenche pas (composantes d'interversion de 5 mots au maximum), mais rien ne le garantit pour un autre dictionnaire.
7. `--arbre` n'énumère pas « toutes les suites » : il n'enregistre que les chemins terminaux, dans l'ordre DFS, avec un plafond de 50 et un budget global ; la troncature par budget est silencieuse et la suite optimale peut manquer.
8. Deux dictionnaires coexistent dans le dépôt : l'en-tête du fichier Python et `archive/mots_fr_v1.txt` décrivent 43 690 mots issus de la fusion de deux listes GitHub ; le `mots_fr.txt` racine actuel en contient 85 574, issus de Lexique 3.83 (D5). `trouver_dico` charge l'un ou l'autre selon le répertoire d'exécution.

---

## 2. Règles réellement codées

### 2.1 Normalisation

```python
def sans_accents(texte):
    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose
                   if unicodedata.category(c) != "Mn")          # L56-60

def normaliser(mot):
    return sans_accents(mot.strip().lower())                     # L63-64
```

- **Ordre des opérations** : `strip()` (espaces de bord uniquement), puis `lower()`, puis NFD, puis suppression de tous les caractères de catégorie Unicode `Mn` (marques non espacées).
- **Accents** : `é`, `è`, `ê`, `ë` deviennent `e` ; `ç` devient `c` (la cédille est une marque combinante). Deux graphies qui ne diffèrent que par des accents ont donc la même forme normalisée.
- **Ligatures et caractères spéciaux** : `œ`, `æ`, `ß`, `ø` ne sont **pas** translittérés par NFD. Ils restent hors de l'alphabet `a-z` et sont écartés du dictionnaire par le filtre de `charger_dictionnaire`. Aucune règle du code ne les transforme en `oe`, `ae`, `ss`, `o`.
- **Alphabet** : le dictionnaire impose `mot.isascii() and mot.isalpha()` (L96), donc uniquement `a-z` après passage en minuscules. Le **mot de départ n'est pas soumis à ce filtre** : `normaliser(args.mot)` (L290) accepte des chiffres, espaces internes, ponctuation ou lettres non ASCII. Une suppression peut donc retirer un caractère hors `a-z` et produire un mot du dictionnaire (par exemple un mot de départ contenant une espace interne dont la suppression donne un mot valide). C'est un écart possible avec D2, qui prévoit l'alphabet `a-z` uniquement ; à trancher (§6).
- **Chaîne vide** : `if not mot: sys.exit("Mot vide.")` (L291-292) après normalisation.
- **Dépendance Unicode** : le résultat de NFD et les catégories `Mn` dépendent de la version d'Unicode embarquée dans Python ; le modèle mathématique devra fixer cette dépendance ou l'abstraire.

### 2.2 Dictionnaire

```python
def charger_dictionnaire(chemin, longueur_min):
    mots = set()
    with open(chemin, encoding="utf-8", errors="replace") as fichier:
        for ligne in fichier:
            mot = normaliser(ligne)
            if len(mot) >= longueur_min and mot.isascii() and mot.isalpha():
                mots.add(mot)
    return mots                                                  # L89-98
```

- Une entrée par ligne ; les lignes sont normalisées comme ci-dessus. Les lignes vides, non ASCII, non alphabétiques, ou plus courtes que `longueur_min` sont **silencieusement ignorées**.
- `errors="replace"` remplace les octets invalides par `U+FFFD`, qui est ensuite écarté par le filtre ASCII : une ligne mal encodée disparaît sans message.
- Le résultat est un `set` : les doublons sont fusionnés, l'ordre du fichier est perdu. L'ensemble est fini.
- `trouver_dico` (L67-86) cherche `--dico`, puis `mots_fr.txt`, `words.txt`, `dico.txt` à côté du script et dans le répertoire courant.
- **État mesuré du dictionnaire contemporain de v1** (`archive/mots_fr_v1.txt`) : 43 690 lignes, aucune ligne vide, aucun doublon exact, 100 % ASCII minuscule `a-z`, longueurs de 2 à 25. Répartition 2→12 lettres : 64, 416, 1 253, 2 899, 4 877, 6 316, 6 793, 6 362, 5 147, 3 672, 2 477. L'en-tête de `archive/mots_v1.py` (L25-28) décrit bien cette fusion et annonce 43 690 mots : il est cohérent avec l'archive.
- **Note de périmètre** : `mots_fr.txt` à la racine du dépôt a été remplacé depuis par un dictionnaire Lexique 3.83 de 85 574 mots. Il est hors du périmètre de cet audit ; exécuter `archive/mots_v1.py` depuis la racine le chargerait par défaut et changerait les résultats observés.

### 2.3 Interversion

```python
def par_interversion(self, mot):
    resultat, vus = [], set()
    lettres = list(mot)
    for i in range(len(mot)):
        for j in range(i + 1, len(mot)):
            if lettres[i] == lettres[j]:
                continue          # echanger deux lettres identiques = rien
            lettres[i], lettres[j] = lettres[j], lettres[i]
            candidat = "".join(lettres)
            lettres[i], lettres[j] = lettres[j], lettres[i]
            if candidat != mot and candidat in self.mots and candidat not in vus:
                vus.add(candidat)
                resultat.append(candidat)
    return resultat                                              # L114-128
```

- Positions `i < j`, échange des caractères, puis test d'appartenance au dictionnaire.
- **Lettres identiques** : si `lettres[i] == lettres[j]`, la boucle passe (`continue`, L120-121). C'est cohérent avec D3 : échanger deux lettres identiques ne constitue pas une transition (le mot serait inchangé).
- La condition `candidat != mot` (L125) est redondante avec l'exclusion des lettres identiques : deux positions distinctes portant des lettres distinctes donnent toujours un mot différent.
- **Déduplication** : `vus` évite qu'un même mot soit proposé plusieurs fois lorsque plusieurs échanges distincts donnent le même résultat (possible avec des lettres répétées). La relation mathématique est ensembliste : une transition existe ou non, indépendamment du nombre de témoins.
- **Longueur minimale** : aucun test explicite, mais l'échange conserve la longueur et la cible doit être dans le dictionnaire, déjà filtré à `>= longueur_min`.
- **Ordre** : déterministe, par `(i, j)` croissants. L'ordre du `set` du dictionnaire n'intervient pas (seulement l'appartenance).

### 2.4 Suppression

```python
def par_suppression(self, mot):
    resultat = []
    for i in range(len(mot)):
        candidat = mot[:i] + mot[i + 1:]
        if (len(candidat) >= self.longueur_min
                and candidat in self.mots
                and candidat not in resultat):
            resultat.append(candidat)
    return resultat                                              # L130-139
```

- Une seule lettre retirée, à n'importe quelle position.
- La cible doit avoir au moins `longueur_min` lettres et appartenir au dictionnaire. Le test de longueur est redondant avec le filtrage du dictionnaire, mais il documente la règle.
- **Lettres répétées** : supprimer deux positions différentes peut produire le même mot (par exemple les deux `t` de `ette` donnent `ete`). `candidat not in resultat` (L137) déduplique : c'est bien une seule transition, avec plusieurs témoins possibles.
- La suppression est autorisée depuis le mot de départ même s'il n'appartient pas au dictionnaire : seule la cible est testée.

### 2.5 Transition et successeurs

```python
def successeurs(self, mot):
    return self.par_interversion(mot) + self.par_suppression(mot)  # L141-143
```

- Une transition est **exactement une** des deux opérations, jamais les deux à la fois.
- `successeurs` concatène les interversions puis les suppressions ; cette fonction n'est utilisée que par `toutes_les_suites` (`--arbre`), pas par `meilleure_suite`.
- Le code ne vérifie pas que le mot source appartient au dictionnaire. Pour tous les mots sauf le mot de départ, cela résulte de la construction (ils ont été obtenus comme cibles valides). Cette absence de test est donc cohérente avec D1, mais elle rend le mot de départ structurellement spécial.

### 2.6 Statut du mot de départ

- `main` normalise le mot (L290), refuse la chaîne vide (L291-292), puis charge le dictionnaire (L294-295).
- `if mot not in mots:` affiche seulement un avertissement (L305-307) et **continue** : D1 est respecté par cette version.
- **Arrêt prématuré** :

  ```python
  if len(mot) <= args.min:
      print()
      print("Mot trop court : aucune suppression possible.")
      return                                                   # L309-312
  ```

  Ce test intervient **avant** `jeu.meilleure_suite(mot)` (L314). Or, à `len(mot) == args.min`, aucune suppression n'est possible (elle descendrait sous le minimum), mais une **interversion** peut produire un autre mot du dictionnaire de même longueur. Le programme affiche donc « aucune suppression possible » et s'arrête, alors qu'une transition existe. Vérification ponctuelle : pour `Jeu({"ae"}, longueur_min=2).meilleure_suite("ea")`, on obtient `['ea', 'ae']`, mais la ligne de commande n'atteindrait jamais cet appel pour `ea`.
- Si `len(mot) < args.min`, l'arrêt est cohérent avec l'idée qu'aucun mot du dictionnaire ne peut être atteint (les interversions conservent une longueur inférieure au minimum, les suppressions la diminuent encore).
- Si le mot de départ est absent du dictionnaire et qu'aucune transition n'existe, `meilleure_suite` renvoie `[mot]` et `main` affiche « Aucune operation possible : ce mot est deja une impasse. » (L317-319).
- **Alphabet du départ** : voir §2.1. Le départ peut contenir des caractères hors `a-z` ; une suppression peut les retirer pour atteindre un mot valide. Aucune validation ni message ne l'empêche.

### 2.7 Critère de comparaison et optimalité

```python
def _cle(self, suite):
    """Critere de comparaison : suite la plus longue, puis mot final court."""
    return (len(suite), -len(suite[-1]), tuple(suite))           # L173-175
```

- `meilleure_suite` initialise `meilleure = [mot]` (L183), puis remplace ce candidat lorsque `self._cle(candidat) > self._cle(meilleure)` (L190 et L196). Les comparaisons sont strictes : en cas d'égalité parfaite, le premier candidat rencontré est conservé.
- **Ordre réel** : (1) longueur totale maximale ; (2) à longueur égale, `-len(suite[-1])` maximal, donc **mot final le plus court** ; (3) à égalité des deux premiers critères, `tuple(suite)` **maximal** au sens de l'ordre lexicographique de Python.
- **Écart avec D4** : D4 demande une « suite lexicographiquement croissante (comparaison de tuples) ». Si « croissante » signifie « le plus petit tuple l'emporte », le code fait l'inverse : il maximise le tuple.
  Exemple concret et minimal : dictionnaire `{"ab", "ac"}`, départ `"abc"`. Deux chemins de longueur 2 et de même mot final (longueur 2) existent : `("abc", "ab")` et `("abc", "ac")`. Le code renvoie `['abc', 'ac']`, car il compare
  `(2, -2, ("abc", "ab")) < (2, -2, ("abc", "ac"))`
  et conserve donc le tuple le plus grand. Un « ordre croissant » aurait retenu `("abc", "ab")`.
- **Optimalité** : le code cherche une suite de longueur maximale sous réserve des budgets (§4.3, §4.4). Il ne renvoie pas seulement un chemin maximal : lorsqu'un successeur existe, un candidat strictement plus long est construit et comparé. Une suite optimale se termine nécessairement sur un mot sans successeur non visité, mais l'inverse n'est pas vrai (un chemin maximal peut être plus court qu'un autre).
- Le critère secondaire « mot final le plus court » n'est pas anodin : à longueur totale égale, il favorise les chemins qui ont supprimé plus de lettres et fait moins d'interversions. Il ne change pas le nombre d'opérations (`len(suite) - 1`).

### 2.8 `_chemins_interversion(mot, budget=20000)`

```python
def _chemins_interversion(self, mot, budget=20000):
    chemins = {mot: [mot]}
    reste = [budget]

    def explorer(courant, chemin):
        if reste[0] <= 0:
            return
        for voisin in self.par_interversion(courant):
            if voisin in chemin:          # pas de retour en arriere
                continue
            nouveau = chemin + [voisin]
            if len(nouveau) > len(chemins.get(voisin) or []):
                chemins[voisin] = nouveau
                reste[0] -= 1
                explorer(voisin, nouveau)

    explorer(mot, [mot])
    return chemins                                               # L147-171
```

- Explore la composante connexe du mot dans le graphe des **interversions entre mots du dictionnaire** ; `mot` lui-même est toujours une clé, même s'il n'est pas dans le dictionnaire.
- `chemins[voisin]` mémorise **un** chemin simple (sans répétition) de `mot` à `voisin`. Il n'est remplacé que si le nouveau chemin est **strictement plus long** (`if len(nouveau) > len(chemins.get(voisin) or [])`, L165). À longueur égale, le premier chemin trouvé est conservé.
- Le garde `if voisin in chemin` (L162) empêche les cycles ; les chemins sont simples.
- **Budget** : `reste` vaut 20 000 par appel, décrémenté uniquement lorsqu'un chemin strictement plus long est enregistré (L167). Le garde `if reste[0] <= 0: return` (L159) est testé **à l'entrée** d'`explorer` ; une fois le budget épuisé, les appels récursifs retournent immédiatement, mais la boucle du cadre parent peut encore enregistrer des chemins améliorants sans récurser. Le budget n'est donc pas un simple « nombre de nœuds explorés ».
- Le budget est **par appel** de `_chemins_interversion`, pas global à l'exécution : chaque appel depuis `meilleure_suite` repart à 20 000.
- **Portée réelle vs commentaire** : le docstring affirme que l'on reste « entre anagrammes » et que « cette famille est toute petite (souvent 2-3 mots) ». La famille pertinente n'est pas la classe d'anagrammes (même multiset de lettres), mais la composante connexe par **échanges simples passant par des mots du dictionnaire**. Elle peut être plus petite et déconnectée.
  Mesures sur `archive/mots_fr_v1.txt` : 42 962 composantes, dont 42 308 isolées ; 591 de taille 2, 54 de taille 3, 7 de taille 4, 2 de taille 5 ; 1 382 mots ont au moins un voisin par interversion. Exemple de composante de taille 5 : `{rues, ruse, suer, sure, user}`.
  La plus grande classe d'anagrammes du dictionnaire v1 compte 6 mots (`aprete`, `aptere`, `arpete`, `epater`, `patere`, `retape`) mais n'a que 3 arêtes internes : elle est donc scindée. La classe `{canter, carnet, creant, encart, nectar, tancer}` n'a qu'une arête, et `{eurent, neutre, retenu, teneur, unetre}` n'en a aucune. Le commentaire « toute la famille d'anagrammes » est donc trompeur : la portée dépend du dictionnaire et des mots intermédiaires.
- Conséquence empirique : sur ce dictionnaire, le budget de 20 000 ne se déclenche pas (composantes de 5 mots au plus). Ce constat est **spécifique aux données** et ne vaut pas pour un dictionnaire arbitraire.

### 2.9 `meilleure_suite`

```python
def meilleure_suite(self, mot):
    if mot in self._memo:
        return self._memo[mot]                                   # L179-180

    self._visites += 1
    meilleure = [mot]

    for atteint, chemin in self._chemins_interversion(mot).items():
        if self._cle(chemin) > self._cle(meilleure):
            meilleure = chemin
        for suivant in self.par_suppression(atteint):
            if suivant in chemin:       # securite anti-boucle
                continue
            candidat = chemin + self.meilleure_suite(suivant)
            if self._cle(candidat) > self._cle(meilleure):
                meilleure = candidat

    self._memo[mot] = meilleure
    return meilleure                                             # L177-200
```

- **Mémorisation** : `_memo` associe à un mot la meilleure suite trouvée depuis ce mot. `_visites` compte les mots effectivement calculés (les appels servis par le cache ne sont pas comptés).
- **Décomposition** : pour chaque anagramme `atteint` atteignable par interversions depuis `mot`, le code considère :
  1. le chemin d'interversions seul (`chemin`), qui peut déjà être la meilleure suite ;
  2. chaque suppression `suivant` depuis `atteint`, suivie de la meilleure suite depuis `suivant`.
  Toute suite admissible alterne des phases d'interversions (longueur constante) et des suppressions (longueur strictement décroissante). Cette décomposition couvre donc toutes les suites, **à condition que `_chemins_interversion` ait atteint toutes les anagrammes pertinentes** (donc hors troncature par budget).
- Le test `if suivant in chemin` (L193) est **vacant** dans les règles actuelles : les mots de `chemin` ont tous la longueur de `mot`, tandis que `suivant` a une lettre de moins. Il ne peut jamais être vrai. Ce n'est pas un problème de correction ici, mais c'est un garde-fou trompeur.
- **Mémorisation par mot seul** : le plan demande explicitement d'examiner si `_memo` peut écarter un chemin optimal. Sous les règles actuelles, l'état « mot courant » semble suffisant pour la longueur et l'absence de répétition, pour la raison suivante. Tout appel récursif de `meilleure_suite` porte sur un mot **strictement plus court** (une suppression). La phase d'interversions, elle, est entièrement explorée à l'intérieur de l'appel, à longueur constante, avec son propre garde `voisin in chemin`. Par conséquent, les mots de la suite renvoyée par un appel récursif ont tous une longueur strictement inférieure à celle du mot courant, donc inférieure à celle de tous les mots déjà présents dans le préfixe de l'appelant. Aucun doublon ne peut apparaître à la concaténation, et le cache ne dépend pas de l'ensemble des mots visités au-dessus.
  Cette propriété est **structurelle** et doit être prouvée (dans Lean) avant d'être revendiquée. Elle est fragile : si l'on ajoutait une opération qui conserve ou augmente la longueur, ou si l'on autorisait une suppression vers un mot de même longueur, l'état « mot seul » deviendrait insuffisant. Aucun contre-exemple n'a été trouvé sur 400 petites instances aléatoires (voir §5), ce qui reste une observation empirique.
- **Choix d'un seul préfixe par anagramme** : `_chemins_interversion` ne conserve que le plus long préfixe par anagramme. Pour la longueur, cela semble suffisant : la continuation depuis une anagramme ne dépend que de ce mot (les mots suivants sont plus courts), donc un préfixe plus long donne toujours un candidat au moins aussi long. Pour le départage lexicographique, en revanche, conserver le premier préfixe de longueur égale ne garantit pas le meilleur tuple.
- **Budget** : si `_chemins_interversion` est tronqué, une anagramme peut manquer, et donc une suppression pertinente peut ne jamais être essayée. C'est le seul mécanisme de perte de longueur identifié dans cette fonction. Sur le dictionnaire fourni, les composantes sont trop petites pour atteindre 20 000 (voir §2.8), mais aucun argument général ne couvre un autre dictionnaire.
- **Fin** : la récursion sur les suppressions diminue strictement la longueur, donc sa profondeur est au plus la longueur du mot de départ (≤ 21 pour le dictionnaire fourni). L'exploration des interversions est bornée par le budget et par la simplicité des chemins. La terminaison pratique est donc acquise sur ces données ; la terminaison formelle pour tout dictionnaire fini reste à démontrer.

### 2.10 `toutes_les_suites` et affichage

```python
def toutes_les_suites(self, mot, plafond=50):
    suites = []
    budget = [BUDGET_ARBRE]                                      # 200000

    def explorer(courant, chemin):
        if budget[0] <= 0 or len(suites) >= plafond:
            return
        budget[0] -= 1
        suivants = [v for v in self.successeurs(courant) if v not in chemin]
        if not suivants:
            suites.append(chemin)
            return
        for v in suivants:
            explorer(v, chemin + [v])
            if budget[0] <= 0 or len(suites) >= plafond:
                return

    explorer(mot, [mot])
    return suites                                                # L204-223
```

- **Ce que fait réellement la fonction** : un parcours en profondeur d'abord (DFS) qui n'enregistre un chemin que lorsqu'il est **terminal** (`if not suivants: suites.append(chemin)`). Les préfixes non terminaux ne sont pas enregistrés. Ce n'est donc pas l'ensemble de toutes les suites possibles, mais un échantillon de suites maximales.
- **Ordre** : `successeurs` place les interversions avant les suppressions (L143), donc le DFS descend d'abord dans les variantes par échange de lettres, puis dans les suppressions. Les composantes d'interversion étant petites ici, l'effet est limité, mais l'ordre détermine quelles suites sont atteintes avant le plafond.
- **Budget** : `BUDGET_ARBRE = 200000` (L38) est un compteur global de nœuds visités pour un appel. Il est décrémenté à chaque nœud (L212). Lorsqu'il est épuisé, l'exploration s'arrête sans message.
- **Plafond** : `plafond=50` par défaut, passé depuis `--plafond`. L'exploration s'arrête dès que 50 suites terminales ont été collectées.
- **Troncature silencieuse** : `afficher_arbre` n'affiche le message de troncature que si `len(suites) >= plafond` (L266-268). Si c'est le budget qui a coupé l'exploration avant 50 suites, aucun avertissement n'est affiché ; l'utilisateur peut croire que la liste est complète.
- **Tri d'affichage** : `sorted(suites, key=lambda s: (-len(s), s))` (L262) trie par longueur décroissante, puis par tuple croissant. La suite optimale est marquée `*` uniquement si elle est **exactement** égale à un élément de `suites` (L263-264). Si elle a été omise par le plafond ou le budget, aucune étoile n'apparaît, sans explication.
- **Incohérence possible avec `meilleure_suite`** : `meilleure_suite` et `toutes_les_suites` utilisent les mêmes relations, mais pas le même parcours ni les mêmes budgets. Si `meilleure_suite` a subi une troncature (budget de 20 000) et que `--arbre` en trouve une plus longue, la suite affichée comme optimale peut ne pas être dans la liste étoilée — ou l'inverse.

### 2.11 Affichage et interface

- `decrire_etape` (L230-246) reconstruit une explication textuelle de l'opération. Ce n'est pas une règle du jeu : en cas d'ambiguïté (lettres répétées), il peut désigner une position équivalente plutôt qu'une position canonique ; en cas de mot inattendu, il retourne `"operation inconnue"`.
- `afficher_suite` (L249-252) affiche les étapes dans l'ordre.
- `afficher_arbre` (L255-268) affiche les suites triées et l'étoile.
- `main` (L271-330) gère `--dico`, `--min` (défaut 2), `--arbre`, `--plafond` (défaut 50). Aucune validation de `--min` ni de `--plafond` : `--min 0` ou négatif est accepté par `argparse`, et `--plafond 0` arrête immédiatement l'arbre.
- `f"({jeu._visites} mots analyses)"` (L327) compte les **appels non servis par le cache**, pas les mots du dictionnaire examinés ni les nœuds de `toutes_les_suites` ; le libellé est trompeur.
- Les erreurs utilisent `sys.exit("...")` (code de sortie 1) ; il n'y a pas de code de sortie distinct pour « résultat non optimal » puisqu'aucun résultat n'est jamais étiqueté comme tronqué.

---

## 3. Fonctions qui influencent le résultat

| Fonction | Lignes | Rôle | Influence sur le résultat |
|---|---|---|---|
| `normaliser` | 63-64 | `strip` + minuscules + suppression des accents | **Directe** : forme du mot de départ et des entrées du dictionnaire |
| `sans_accents` | 56-60 | NFD + retrait des marques `Mn` | **Directe**, via `normaliser` : fusion de graphies accentuées |
| `charger_dictionnaire` | 89-98 | Lecture, normalisation, filtrage `>= min`, ASCII, alpha, `set` | **Directe** : définit l'ensemble `D` |
| `par_interversion` | 114-128 | Voisins par échange de deux positions distinctes | **Directe** : arêtes du graphe, y compris la règle D3 |
| `par_suppression` | 130-139 | Voisins par retrait d'une lettre, cible dans `D` et `>= min` | **Directe** : arêtes du graphe |
| `_chemins_interversion` | 147-171 | Exploration des anagrammes par échanges successifs, budget 20 000 | **Directe** : ensemble des préfixes considérés ; une troncature peut retirer une solution |
| `meilleure_suite` | 177-200 | Recherche mémorisée de la meilleure suite | **Directe** : résultat final, ordre de comparaison, cache |
| `toutes_les_suites` | 204-223 | DFS des suites terminales, budget 200 000, plafond | **Directe sur `--arbre` uniquement** |
| `_cle` | 173-175 | Clé `(longueur, -longueur finale, tuple)` | **Directe** : départage des candidats |
| `successeurs` | 141-143 | Concaténation interversions + suppressions | **Indirecte** : utilisée seulement par `toutes_les_suites` |
| `main` | 271-330 | Lecture des arguments, arrêt précoce, affichage | **Directe** : peut empêcher l'appel à `meilleure_suite` (`len(mot) <= min`) |
| `decrire_etape` | 230-246 | Texte explicatif | **Aucune** sur la suite, uniquement sur l'affichage |
| `afficher_suite`, `afficher_arbre` | 249-268 | Affichage, tri, étoile | **Aucune** sur la suite calculée ; peut masquer une troncature |

---

## 4. Écarts possibles entre le comportement et l'objectif annoncé

### 4.1 Arrêt avant recherche à la longueur minimale (défaut fonctionnel)

`main` retourne dès `len(mot) <= args.min` (L309-312). À `len(mot) == args.min`, une interversion reste possible : elle conserve la longueur et peut mener à un autre mot du dictionnaire. Le message « aucune suppression possible » est vrai mais la conclusion « aucune opération possible » est fausse. Vérifié sur un dictionnaire minimal : `Jeu({"ae"}, 2).meilleure_suite("ea")` renvoie `["ea", "ae"]`, alors que le chemin CLI n'appelle jamais cette fonction.
**Statut** : écart certain entre le code et la règle « interversion autorisée » ; la correction attend une décision sur le comportement souhaité à `len == min` (§6).

### 4.2 Départage des ex æquo

Le code maximise `tuple(suite)` (L175, L190, L196). Il conserve aussi le premier chemin de longueur égale dans `_chemins_interversion` (L165, comparaison stricte). Deux conséquences :
- si D4 signifie « plus petit tuple », le résultat est systématiquement inversé sur le troisième critère ;
- même si D4 signifiait « plus grand tuple », le choix du premier préfixe de longueur égale dans `_chemins_interversion` ne garantit pas le meilleur tuple global.

Exemple minimal : dictionnaire `{"ab", "ac"}`, départ `"abc"` → `["abc", "ac"]`, alors que `("abc", "ab")` est le plus petit tuple. **Statut** : divergence à confirmer, puis à corriger ou à documenter.

### 4.3 Budget de 20 000 dans `_chemins_interversion`

- Budget **par appel**, non exposé en ligne de commande, non journalisé.
- Décrémenté seulement sur amélioration stricte ; le garde est testé à l'entrée d'`explorer`, ce qui permet encore des enregistrements après épuisement dans les cadres parents.
- Une troncature peut faire manquer une anagramme et donc une suppression optimale ; le résultat est alors présenté comme optimal sans réserve.
- Sur le dictionnaire v1 (`archive/mots_fr_v1.txt`), le budget ne se déclenche pas : la plus grande composante d'interversion compte 5 mots (au plus 325 chemins simples, par borne grossière). Ce n'est pas une garantie pour un autre dictionnaire, ni une preuve.
**Statut** : risque latent ; à trancher : supprimer le budget, le rendre configurable, ou refuser de présenter le résultat comme optimal s'il est atteint.

### 4.4 Exploration « exhaustive » plafonnée dans `toutes_les_suites`

- N'enregistre que les chemins **terminaux**, pas tous les préfixes.
- Budget global de 200 000 nœuds et plafond de 50 suites ; l'un ou l'autre peut couper.
- Troncature par budget **silencieuse** ; le message n'apparaît que si le plafond de suites est atteint.
- La suite optimale n'est pas nécessairement parmi les 50 premières suites terminales du DFS ; l'étoile peut manquer.
- Le nom `toutes_les_suites` et le texte « Toutes les suites possibles » (L258) sont donc trompeurs.
**Statut** : écart de documentation et de garantie ; à trancher : énumération complète, échantillon explicitement étiqueté, ou autre contrat pour `--arbre`.

### 4.5 Alphabet du mot de départ non contrôlé

Le dictionnaire est filtré sur `a-z`, mais `normaliser(args.mot)` ne l'est pas. Un mot de départ contenant une espace interne, un chiffre, un tiret ou une lettre non ASCII peut perdre ce caractère par suppression et atteindre un mot valide. Exemple conceptuel : un départ `chi en` (avec espace) peut donner `chien` par suppression de l'espace, si `chien` est dans le dictionnaire. Le code l'autorise ; D2 dit « alphabet a-z uniquement ».
**Statut** : ambiguïté de spécification, pas nécessairement un bug ; à trancher.

### 4.6 Dictionnaire non documenté de façon cohérente

- L'en-tête du programme (L25-28) décrit une fusion de deux listes GitHub et 43 690 mots : c'est exactement le contenu de `archive/mots_fr_v1.txt`. Mais le dictionnaire racine actuel (`mots_fr.txt`, hors périmètre) contient 85 574 mots issus de Lexique 3.83 (D5). Deux dictionnaires coexistent donc dans le dépôt, et `trouver_dico` peut charger l'un ou l'autre selon le répertoire d'exécution.
- Le fichier `mots_fr.txt` lui-même ne contient aucun en-tête de provenance ni de version.
- Le chargement ignore silencieusement les entrées non conformes (`errors="replace"`, filtre ASCII/alpha/longueur).
- Le nombre de mots affiché par `main` (`len(mots)`) dépend donc du filtre et du fichier ; ce n'est pas une propriété du jeu.
**Statut** : documentation à corriger ; la source et le filtre exacts doivent être figés pour que les preuves et les tests portent sur le même `D`.

### 4.7 Portée réelle des interversions

Le docstring de `_chemins_interversion` suggère que l'on explore « toute la famille d'anagrammes » et qu'elle est « souvent 2-3 mots ». En réalité :
- la famille explorée est la composante connexe par échanges simples **à travers des mots du dictionnaire** ;
- elle peut être beaucoup plus petite qu'une classe d'anagrammes, et déconnectée : dans le dictionnaire v1, la classe `{eurent, neutre, retenu, teneur, unetre}` n'a aucune arête interne, et `{canter, carnet, creant, encart, nectar, tancer}` n'en a qu'une ;
- elle peut aussi dépasser 3 mots : la plus grande composante du dictionnaire v1 compte 5 mots.
Ce n'est pas une erreur de résultat (la règle exige que chaque mot intermédiaire soit valide), mais la justification du budget et le commentaire sont inexacts.

### 4.8 Mémorisation par mot seul

Aucun contre-exemple trouvé ; l'analyse de §2.9 suggère que le cache est sûr **pour la longueur et la simplicité** sous les règles actuelles, grâce à la décroissance stricte de la longueur à chaque appel récursif. En revanche :
- la propriété n'est pas prouvée ;
- elle dépend entièrement de la forme du jeu (pas d'opération qui conserve la longueur en dehors de la phase d'interversions locale) ;
- le garde `if suivant in chemin` ne joue aucun rôle et pourrait donner une fausse impression de sûreté.
**Statut** : point à prouver dans Lean (état = mot courant) et à surveiller si les règles évoluent.

### 4.9 Optimalité non démontrée et vocabulaire

Le plan exige de distinguer **maximum** et **maximal**. Le code semble viser le maximum par longueur (il compare tous les candidats et non seulement les extensions immédiates), mais :
- aucune preuve n'est fournie ;
- les budgets peuvent le transformer en recherche tronquée ;
- le message « Resultat : N operation(s) » ne signale jamais une troncature ;
- `toutes_les_suites` ne prouve rien non plus : elle échantillonne.

**Réfutation empirique.** Une recherche ciblée sur les classes d'anagrammes (`tests/find_counterexample_v1.py`) a trouvé un contre-exemple : avec `D = {aabc, abac, baac, baca}` et `s = abac`, v1 renvoie 3 mots (`abac, baac, baca`) alors que l'optimum en compte 4 (`abac, aabc, baac, baca`). v1 n'est donc **pas optimal en général**. L'analyse détaillée figure dans `docs/algorithm-analysis.md` §3.

### 4.10 Petites fragilités d'interface

- `--min` et `--plafond` ne sont pas validés (valeurs nulles ou négatives acceptées).
- `_visites` est présenté comme « mots analysés » alors qu'il compte les mots calculés hors cache.
- `decrire_etape` peut produire un texte générique ou désigner une position équivalente quand des lettres sont répétées ; sans effet sur la suite.
- `errors="replace"` masque les problèmes d'encodage du dictionnaire.
- Aucun `sys.setrecursionlimit` : une composante d'interversion ou un chemin très profond pourrait lever `RecursionError` sur un dictionnaire adversarial, même si les données fournies restent loin de cette limite.
- La normalisation dépend de la version d'Unicode de Python ; deux environnements peuvent, en principe, ne pas normaliser exactement de la même façon.

---

## 5. Observations reproductibles (empiriques, non probantes)

Les constats suivants ont été obtenus en important `archive/mots_v1.py` sans le modifier, avec Python 3.10.11.

1. **Statistiques du dictionnaire** (`archive/mots_fr_v1.txt`, dictionnaire contemporain de v1) : 43 690 lignes, 0 vide, 0 doublon exact, 0 caractère non ASCII, longueurs 2 à 25 ; après normalisation, toujours 43 690 mots distincts.
2. **Interversion à la longueur minimale** :
   ```python
   Jeu({"ae"}, longueur_min=2).meilleure_suite("ea")  # -> ['ea', 'ae']
   Jeu({"ae"}, longueur_min=2).par_interversion("ea") # -> ['ae']
   ```
   Pourtant, `main` retourne avant l'appel pour `len("ea") <= 2`.
3. **Départage** :
   ```python
   Jeu({"ab", "ac"}, 2).meilleure_suite("abc")  # -> ['abc', 'ac']
   _cle(["abc", "ab"]) == (2, -2, ("abc", "ab"))
   _cle(["abc", "ac"]) == (2, -2, ("abc", "ac"))
   ```
   Le code maximise le tuple : il conserve `ac`.
4. **Troncature par budget** (dictionnaire artificiel en chaîne) :
   ```python
   D = {"abcd", "bacd", "bcad", "bcda", "cbda"}
   Jeu(D, 2)._chemins_interversion("abcd", budget=1)
   # -> {'abcd': ['abcd'], 'bacd': ['abcd', 'bacd']}
   Jeu(D, 2)._chemins_interversion("abcd")
   # -> 5 entrées, jusqu'à ['abcd', 'bacd', 'bcad', 'bcda', 'cbda']
   ```
   Ceci illustre le mécanisme, pas un cas réel.
5. **Composantes d'interversion du dictionnaire v1** (`archive/mots_fr_v1.txt`) : 42 962 composantes ; 42 308 isolées ; 591 de taille 2 ; 54 de taille 3 ; 7 de taille 4 ; 2 de taille 5 ; maximum de 5 mots par composante. 1 382 mots ont au moins un voisin. Une même classe d'anagrammes peut être scindée : `{eurent, neutre, retenu, teneur, unetre}` n'a aucune arête interne, `{canter, carnet, creant, encart, nectar, tancer}` n'en a qu'une.
6. **Comparaison à un oracle exhaustif** : 400 dictionnaires aléatoires de 3 à 9 mots, composés de mots de 2 à 4 lettres sur `{a,b,c}`, avec longueur minimale 2. Pour chacun, un DFS exhaustif indépendant a énuméré tous les chemins simples ; `meilleure_suite` a été comparée sur la longueur et l'absence de doublons. Résultat : 0 divergence de longueur, 0 suite avec doublon. **Ce résultat ne prouve rien** : il ne couvre ni les grands dictionnaires, ni les budgets atteints, ni les ex æquo, ni le dictionnaire réel. Une recherche **ciblée** sur les classes d'anagrammes (`tests/find_counterexample_v1.py`) a d'ailleurs trouvé un contre-exemple, décrit en §4.9.

---

## 6. Décisions à valider

Les questions ci-dessous ne sont **pas tranchées** par cet audit. Certaines sont déjà couvertes par D1–D5 ; il reste alors à confirmer que la conséquence pratique est bien celle voulue.

### A. Mot de départ

1. **A1.** D1 autorise un départ absent du dictionnaire. Confirme-t-on qu'une suite d'un seul mot `[départ]` est un résultat admissible lorsque aucune transition n'existe ? La CLI l'affiche comme « impasse » ; est-ce le contrat attendu ?
2. **A2.** Le mot de départ doit-il être dans `a-z*` après normalisation, ou accepte-t-on des caractères hors alphabet (espace, chiffre, ponctuation, lettre non ASCII) qui pourraient être supprimés pour atteindre un mot valide ? Le code actuel les accepte ; D2 semble les exclure.
3. **A3.** À `len(départ) == --min`, faut-il autoriser la recherche d'interversions (le code s'arrête avant) ? À `len(départ) < --min`, faut-il refuser l'instance ou considérer qu'il n'y a pas de chemin ?
4. **A4.** `--min` doit-il être validé (par exemple `>= 1` ou `>= 2`) ? S'applique-t-il au mot de départ, au dictionnaire, ou aux deux ?
5. **A5.** La variante `--strict` de D1 doit-elle exiger le départ dans `D` avant toute autre validation, et quel message/code de sortie en cas d'échec ?

### B. Normalisation et dictionnaire

6. **B1.** `œ`, `æ`, `ß`, `ø`, les apostrophes et les traits d'union doivent-ils être rejetés (hors `a-z`), translittérés, ou ignorés ? Le code actuel les rejette du dictionnaire et ne les translittère pas.
7. **B2.** Quelle source fait foi pour D5 : Lexique 3.83 avec le filtre annoncé (fréquences films+livres, entrées non capitalisées, seuil cumulé ≥ 0,1 par million, longueur ≥ 2, 85 574 mots), ou la description de l'en-tête du fichier Python (fusion de deux listes GitHub, 43 690 mots) ?
8. **B3.** Les entrées du dictionnaire hors `a-z`, vides ou trop courtes doivent-elles être ignorées silencieusement (comportement actuel), signalées, ou provoquer une erreur ?
9. **B4.** Le dictionnaire doit-il être considéré comme un ensemble (doublons fusionnés) et sans ordre, ou un ordre stable est-il requis pour la reproductibilité du départage ?
10. **B5.** La normalisation doit-elle être figée par une version d'Unicode / de Python, ou le modèle doit-il ignorer ces détails en supposant un alphabet abstrait ?

### C. Transitions

11. **C1.** D3 exclut l'échange de deux lettres identiques. Confirme-t-on qu'une transition doit toujours changer le mot (pas de boucle sur soi-même) ?
12. **C2.** Quand plusieurs positions produisent le même mot par suppression (lettres répétées), s'agit-il d'une seule transition (sémantique ensembliste, comme le code) ou de transitions multiples ? Cela peut-il compter dans un critère de départage ?
13. **C3.** Une transition peut-elle partir d'un mot hors dictionnaire autre que le départ ? Le code ne teste jamais la source ; sa construction fait que seul le départ peut être hors de `D`. Confirme-t-on cette asymétrie ?
14. **C4.** Une suppression qui retire un caractère hors `a-z` du mot de départ est-elle une transition légale ? (Voir A2.)

### D. Objectif et départage

15. **T1.** D4 dit « suite lexicographiquement croissante (comparaison de tuples) ». Faut-il retenir le **plus petit** tuple (ordre croissant) ou le **plus grand** ? Le code retient le plus grand ; l'exemple `{"ab","ac"}` / `"abc"` le montre.
16. **T2.** L'ordre lexicographique porte-t-il sur le tuple des mots, comparés comme chaînes Unicode (ordre des points de code, comme Python), ou sur une autre convention (ordre alphabétique français, concaténation avec séparateur) ?
17. **T3.** Le critère « mot final le plus court » est-il bien un critère **secondaire** après la longueur totale, et non un objectif principal ? Le code l'applique après la longueur.
18. **T4.** En cas d'égalité parfaite des trois critères, la première suite rencontrée est conservée. Cette dépendance à l'ordre de parcours est-elle acceptable, ou faut-il un ordre canonique indépendant de l'implémentation ?
19. **T5.** Le résultat doit-il être unique ? Avec l'ordre total proposé (longueur, longueur finale, tuple), il l'est ; sans lui, plusieurs suites peuvent être « optimales ».

### E. Budgets et garanties

20. **E1.** Que faire du budget de 20 000 dans `_chemins_interversion` : le supprimer, l'exposer, ou garantir qu'un résultat obtenu après troncature est explicitement marqué comme non optimal ? Sur le dictionnaire fourni il ne se déclenche pas, mais aucun argument général ne le garantit.
21. **E2.** `--arbre` doit-il énumérer toutes les suites terminales (énumération exhaustive, éventuellement coûteuse), un échantillon explicitement étiqueté, ou seulement les suites de longueur maximale ? Le comportement actuel (50 suites, budget 200 000, troncature silencieuse) n'est pas « toutes les suites ».
22. **E3.** Accepte-t-on que `--arbre` puisse ne pas contenir la suite optimale et que l'étoile soit absente ? Faut-il un message distinct pour « budget épuisé » et « plafond atteint » ?
23. **E4.** Le cache `_memo` par mot seul doit-il être conservé ? L'analyse suggère qu'il est sûr sous les règles actuelles, mais cela doit être prouvé ; si les règles changent, faut-il inclure l'ensemble des mots visités dans l'état ?
24. **E5.** Quel niveau de garantie pour la version Python : résultat « certifié » (impossible sans preuve de correspondance), résultat « non certifié mais testé », ou résultat « potentiellement tronqué » ? Le plan interdit de présenter un résultat tronqué comme optimal.

### F. Sortie et robustesse

25. **F1.** Que doit afficher le programme à `len(départ) == --min` lorsqu'une interversion existe ? Le code actuel dit « Mot trop court : aucune suppression possible » et s'arrête ; faut-il corriger ou documenter ?
26. **F2.** `decrire_etape` fait-il partie du contrat (texte exact, positions canoniques) ou est-ce un simple confort d'affichage ? Le code peut désigner une position équivalente avec des lettres répétées.
27. **F3.** Le libellé `(N mots analyses)` doit-il être corrigé (il compte les calculs hors cache), et faut-il exposer séparément les nœuds visités par `--arbre` ?
28. **F4.** Faut-il valider `--plafond` (positif) et `--min` (bornes), et fixer des codes de sortie distincts pour les erreurs d'entrée, les résultats tronqués et les résultats complets ?
29. **F5.** Faut-il protéger contre `RecursionError` (limite de récursion, dictionnaire adversarial) et contre les fichiers mal encodés (`errors="replace"` masque les pertes) ?

---

## 7. Limites de cet audit

- Aucune preuve formelle n'était produite au moment de cet audit ; Lean n'était alors pas installé. **Mise à jour du 13/12/2026** : Lean 4.36.0 et Mathlib v4.36.0 sont installés, et `lean/` contient une formalisation vérifiée de l'algorithme exhaustif de référence (voir `docs/lean.md`). Cette preuve ne certifie ni `mots_v1.py` ni `mots.py`.
- Le fichier `mots.py` à la racine n'a pas été lu ni utilisé, conformément à la consigne ; seul `archive/mots_v1.py` fait foi pour cet audit.
- Les statistiques de dictionnaire et les composantes d'interversion sont des mesures sur `archive/mots_fr_v1.txt`, dictionnaire contemporain de v1 ; elles ne valent pas pour un autre fichier (ni pour le `mots_fr.txt` racine actuel, de 85 574 mots).
- Les exécutions ponctuelles ne couvrent pas toutes les branches de la CLI (notamment `--arbre` sur de grands mots, les erreurs d'encodage, les valeurs limites de `--min` et `--plafond`).
- Les divergences de départage et d'arrêt précoce sont démontrées sur de petits exemples ; leur correction a été répercutée dans la spécification, les tests et la formalisation Lean de la version actuelle (voir `docs/lean.md`).
