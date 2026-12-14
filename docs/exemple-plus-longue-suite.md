# Exemple de référence — la plus longue suite du vrai dictionnaire

> Exemple produit dans le cadre du plan de certification de bout en
> bout (`docs/plan-certification-bout-en-bout.md`, Phase 6). Toutes les
> commandes ci-dessous ont été réellement exécutées le 2026-12-14 ;
> les sorties sont reproduites sans retouche.

## 1. Deux lectures de « le mot le plus long »

Sur le dictionnaire réel `D_2 = mots_fr.txt` (85 574 mots, longueurs
2–21, SHA-256 `910e5e38…`) :

- **Mots les plus longs** : `cinematographiquement` et
  `constitutionnellement` (21 lettres). Mais ce sont des mots isolés :
  leur suite optimale se réduit au mot seul (aucun successeur n'est
  dans `D_2`). Mauvais exemple de jeu.
- **Plus longue suite optimale** : **18 mots**, en 17 opérations.
  Un balayage exhaustif des 85 574 mots de départ (moteur Python,
  DP de `mots.py`, ~1,3 s) montre que 5 départs atteignent cette
  longueur :

| Départ | Mot final | Suite (18 mots) |
|---|---|---|
| `amuserais` | `es` | amuserais → … → es (ci-dessous) |
| `amuserait` | `es` | amuserait → amuserai → *(même queue)* |
| `presideras` | `re` | presideras → presidera → presider → resider → desirer → desire → reside → redise → redis → rides → dires → ires → ries → rise → sire → ire → rie → re |
| `revelerais` | `va` | revelerais → releverais → eleverais → leverais → revelais → relevais → relevai → revelai → leverai → levera → revela → releva → eleva → leva → lave → lav → val → va |
| `revelerait` | `va` | revelerait → releverait → eleverait → leverait → revelait → relevait → relevai → revelai → leverai → levera → revela → releva → eleva → leva → lave → lav → val → va |

Entre suites de même longueur, le départage D4 (mot final le plus
court, puis plus petit tuple lexicographique) retient **`amuserais`** :
tous les finals ont 2 lettres, et son tuple est le plus petit.

## 2. La suite retenue, pas à pas

```
 1. amuserais
 2. amuserai       <- on supprime « s » (lettre 9)
 3. amusera        <- on supprime « i » (lettre 8)
 4. amuser         <- on supprime « a » (lettre 7)
 5. mauser         <- on échange « a » et « m » (lettres 1 et 2)
 6. maures         <- on échange « s » et « r » (lettres 4 et 6)
 7. amures         <- on échange « m » et « a » (lettres 1 et 2)
 8. mures          <- on supprime « a » (lettre 1)
 9. muser          <- on échange « r » et « s » (lettres 3 et 5)
10. muse           <- on supprime « r » (lettre 5)
11. mues           <- on échange « s » et « e » (lettres 3 et 4)
12. meus           <- on échange « u » et « e » (lettres 2 et 3)
13. emus           <- on échange « m » et « e » (lettres 1 et 2)
14. eus            <- on supprime « m » (lettre 2)
15. sue            <- on échange « e » et « s » (lettres 1 et 3)
16. use            <- on échange « s » et « u » (lettres 1 et 2)
17. se             <- on supprime « u » (lettre 1)
18. es             <- on échange « s » et « e » (lettres 1 et 2)
```

17 opérations : 7 suppressions et 10 interversions. Le mot final
`es` (2 lettres) est le minimum atteignable sous `m = 2`.

## 3. Vérification par le chemin certifié (triple accord)

L'exemple a été vérifié par trois voies indépendantes, qui rendent
**exactement la même suite de 18 mots** :

1. **DP Python sur le dictionnaire complet** (`mots.py`, admissibilité
   revérifiée par `verifier_suite`) — c'est le balayage du §1.
2. **Moteur Lean certifié** (`mots_verifie`, moteur `Mots.best`
   prouvé, contrôle interne `verifier` avant affichage) exécuté sur
   la **clôture atteignable** d'`amuserais` : 66 mots, archivés dans
   `cloture_amuserais.txt` (même répertoire). Sortie réelle :

   ```
   Dictionnaire : .../cloture_amuserais.txt (66 mots)
   Mot de depart : « amuserais » (9 lettres)
     1. amuserais  ...  18. es
   Resultat : 17 operation(s), de « amuserais » a « es » (2 lettre(s)).
   Suite optimale exacte (aucun budget, aucun resultat tronque). [4808 ms]
   exit=0
   ```

   Restreindre à la clôture préserve l'optimum : tout chemin admissible
   depuis `amuserais` ne visite que des mots atteignables, donc la
   suite optimale sur la clôture est celle sur `D_2` complet. (Le
   théorème formel de clôture reste à écrire — Phase 5 du plan ; le
   chargement du dictionnaire complet par le moteur, quadratique,
   n'a pas été exécuté ici.)
3. **Enveloppe `--certifie`** sur la clôture : moteur Lean invoqué,
   suite revérifiée et identique à la DP — « Suite optimale exacte
   certifiée », exit 0.
4. **Oracle exhaustif indépendant** (`tests/reference_oracle.py`,
   énumération des chemins simples sur la clôture) : mêmes 18 mots.

## 4. Reproduire

```powershell
python mots.py amuserais                                  # DP, dictionnaire complet
python tools/closure.py amuserais --dico mots_fr.txt --out cloture_amuserais.txt
.\lean\.lake\build\bin\mots_verifie.exe amuserais --dico cloture_amuserais.txt
python mots.py amuserais --certifie --dico cloture_amuserais.txt --moteur lean/.lake/build/bin/mots_verifie.exe
python tests/scan_all_words.py                            # balayage des 85 574 départs
```

> Portée honnête : l'optimalité sur `D_2` complet repose sur la DP
> Python (algorithme prouvé `bestDP_eq_best`, exécution CPython
> testée) corroborée par le moteur Lean et l'oracle sur la clôture.
> C'est le statut actuel du projet (Niveau A/B) — pas encore la
> certification de bout en bout visée par le plan.
