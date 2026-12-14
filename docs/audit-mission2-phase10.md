# Mission 2 — Phase 10 : audit contradictoire

> Tentatives actives de falsification des affirmations du dossier
> (2026-12-14). Un audit contradictoire réussi est un audit qui n'a rien
> trouvé à redire **après avoir sérieusement essayé** ; il ne prouve pas
> l'absence d'anomalie. Les sondes ci-dessous ont été exécutées en
> session (scripts temporaires) ; seules les deux divergences de
> chargeurs ont été épinglées par des tests permanents.

## 1. Méthode

Pour chaque affirmation (optimalité du chemin par défaut, sûreté de
`--certifie`, parité des CLI, robustesse Unicode/fichiers/ressources),
construire l'entrée la plus défavorable raisonnablement accessible :
moteurs substitués produisant des sorties piégées, arguments malformés
en rafale, fichiers hostiles (BOM, CRLF, UTF-8 invalide, ligne de
100 000 caractères), caractères Unicode exotiques, graines de hachage
variables, chaînes géantes, et un balayage différentiel élargi contre
l'oracle (graine neuve, 200 cas).

## 2. Attaques contre `--certifie` (faux moteurs) — 12/12 rejetées ou acceptées à juste titre

Moteur simulé (mock de `subprocess.run`, harnais des tests existants)
produisant : suite correcte (acceptée, code 0) ; suite **admissible mais
non optimale** (rejetée, code 3 — égalité DP) ; suite **inadmissible**
(saut illégal ; rejetée par `verifier_suite`, code 3) ; suite correcte
mais code retour 2 (code 3) ; sortie garbage ou vide (code 3) ; ligne
numérotée piégée supplémentaire en fin de sortie (code 3) ; suite
complète doublée (code 3) ; mauvais mot de départ (code 3) ; `OSError`
du lanceur (code 3) ; espaces/tabulations excédentaires (acceptée — le
parseur est tolérant au format, ce qui est sans conséquence vu l'égalité
exigée) ; **numérotation désordonnée avec les bons mots dans l'ordre**
(acceptée : les numéros ne sont pas authentifiés, mais la suite extraite
doit égaler la DP exactement, donc aucun faux « certifié » ne peut en
résulter). Aucune sortie piégée n'a produit un code 0 avec un résultat
faux.

## 3. Arguments malformés — aucun traceback, parité des codes

15 cas Python (`--min` 0/−1/texte/10²⁴/manquant, `--dico` manquant,
option inconnue, `--plafond` −1/texte, `--certifie`+`--arbre`,
`-- --help`, mot avec `\n`/`\t`, `...`, mot vide) : tous dans {0,2}
selon le contrat, **aucun traceback**. Parité Python ↔ Lean des codes
de sortie sur dictionnaire propre : **11/11 identiques** (nominal,
`--min` bornes et non-entier et géant, `--strict` présent/absent,
hors-domaine, option inconnue, mot vide). Divergences connues et
bornées (Phase 6) : un départ en majuscules ou accentué est normalisé
par Python (code 0) et rejeté par le moteur (code 2) — sens sûr.

## 4. Fichiers piégés

| Fichier | Python | Lean |
|---|---|---|
| BOM UTF-8 en tête | 0, suite correcte | 0, suite correcte |
| CRLF | 0 | 0 |
| Dernière ligne sans `\n` final | 0 | 0 |
| Doublons et casse mélangée | 0 (fusionnées) | 0 (lignes `a-z` retenues) |
| Ligne de 100 000 `a` | 0 | 0 |
| Espaces de bord | 0 (filtrées) | 0 (lignes exclues, suite sur le reste) |
| **Octets UTF-8 invalides** | 0 : ligne remplacée/filtrée, le reste est exploitable | **2 : fichier entier rejeté** |

La dernière ligne est une divergence de chargeurs **dans le sens sûr**
(Lean refuse plutôt que deviner) ; en mode `--certifie`, elle se traduit
par un code 3 bruyant (le moteur échoue), jamais par un faux certifié.
Épinglée par deux tests permanents (`test_chargeur_octets_invalides_filtres`,
`test_dictionnaire_octets_invalides_code2`).

## 5. Unicode (`ν`)

Mappings exotiques mesurés (Python 3.10.11 / Unicode 13.0.0) :
`K` (KELVIN SIGN) → `k`, `Å` → `a`, `İ` → `i` ; `ﬀ`, `ª`, `ſ`, `ǅ`
hors `Σ` (rejetés). Ces trois premiers sont des **conséquences conformes**
de la définition de `ν` (spécification §2.1 : minuscules Unicode, NFD,
retrait des marques `Mn`, échec si hors `Σ`) — pas des anomalies ; ils
rendent la dépendance à la version Unicode de l'interpréteur explicite
(13.0.0 local vs 15.0.0 CI, garde de la Phase 5).

## 6. Déterminisme, affichage borné, ressources

- `PYTHONHASHSEED` ∈ {0, 1, 42} sur le vrai dictionnaire : sorties
  identiques (l'ordre de l'algorithme ne dépend pas du hachage).
- `--arbre --plafond 2` sur dictionnaire à fort branchement :
  troncature **explicitement signalée**, code 0.
- Chaîne géante `a^2500` (dictionnaire `a^2…a^2500`) : code 0 en ~4 s,
  suite complète — dans les plafonds documentés (récursion ≤ 20 000).
  Au-delà, l'échec est bruyant par construction (plafond de récursion) ;
  non sondé à 21 000 en session (coût quadratique de génération) —
  limite assumée de cet audit, déjà documentée (§10.9 de la
  spécification, `docs/tcb.md` §3).
- Sans timeout sur le sous-processus moteur (lecture de code) : un
  moteur substitué qui pend fait pendre `--certifie`. C'est un défaut
  de **disponibilité locale**, pas de correction (aucun faux résultat
  possible) ; aucun timeout n'est imposé car le moteur légitime sur
  dictionnaire complet prend ~12 min (chargement `Finset`).

## 7. Balayage différentiel élargi (chemin par défaut)

200 dictionnaires aléatoires seedés (graine neuve `777`, alphabet
`abcd`, mots 1–5, `m` ∈ {1,2,3}, départs dedans/dehors) : DP Python =
oracle exhaustif sur les 200 cas, **0 écart**. Complète, sans la
remplacer, la preuve exhaustive du petit domaine borné de la suite.

## 8. Verdict

**Aucune anomalie critique trouvée ; aucune correction de code requise.**
Les attaques ont confirmé les propriétés fail-safe revendiquées
(`--certifie` ne certifie jamais un faux ; erreurs bruyantes en codes
2/3, jamais de traceback ni de résultat silencieux faux sur les cas
sondés). Deux divergences de chargeurs sont désormais épinglées par
tests (UTF-8 invalide, §4). Restent assumés et documentés ailleurs :
correspondance Python↔`bestDP` testée et non prouvée sur CPython
(TCB §2.5), identité du binaire moteur non authentifiée (TCB §2.6),
chaîne CI et run post-épinglage en attente du push utilisateur
(Phase 9, `docs/tcb.md` §2.8), validation humaine de la spécification
en attente (TCB §2.9). Suite complète après épinglage : **159 tests OK**.
