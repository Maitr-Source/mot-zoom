import Mots.Search
import Mots.Spec
import Mots.Verify

/-!
# `mots_verifie` — exécutable natif du cœur prouvé

Ce programme est le **Niveau B** du plan : le moteur de recherche est
exactement `Mots.best`, la fonction dont la validité et l'optimalité sont
prouvées dans `Mots/Search.lean`. Le compilateur Lean en produit un binaire
natif ; aucune réimplémentation du calcul n'est faite ici.

Ce qui reste hors de la preuve (couche « de confiance », testée) :

* le chargement du fichier (lecture, découpage des lignes, `trimAscii`,
  exclusion des lignes hors `a-z`) ;
* l'analyse des arguments (`--dico`/`--min` sans valeur ou `--dico`
  suivi d'un autre drapeau, `--min < 1`, mot absent ou hors `a-z` → code 2 ;
  le hors-domaine est signalé (code 0) avant tout chargement du fichier) ;
* l'affichage.

La suite calculée est **revérifiée à l'exécution** (`verifier`) : départ,
absence de répétition, cible dans le dictionnaire, longueur minimale,
transitions successives. Un échec de ce contrôle fait sortir avec le code 3.

Compilation (depuis `lean/`) :

    lake build mots_verifie

Exécution :

    ./.lake/build/bin/mots_verifie chien
    ./.lake/build/bin/mots_verifie chien --dico clotures/chien.txt
    ./.lake/build/bin/mots_verifie chien --dico ../mots_fr.txt --min 2

Le dictionnaire complet fait 85 574 mots : le chargement dans un `Finset` est
quadratique (~12 min). Pour un mot donné, passer la clôture atteignable
(`python tools/closure.py`) donne le même optimum et s'exécute en millisecondes.
-/

open Mots

/-- Affiche un mot. -/
def showWord (w : Word) : String := String.ofList w

/-- Vrai si la chaîne ne contient que des lettres `a-z` (contrat d'entrée de
la spécification : l'exécutable ne traite que des mots déjà normalisés). -/
def isSigmaWord (s : String) : Bool :=
  s.toList.all fun c => 'a' ≤ c && c ≤ 'z'

/-- Le prédicat `a-z` des chaînes est exactement le prédicat calculable
formalisé (`Mots.isSigmaWordB`, `Mots.isSigmaWordB_eq_true`) : l'acceptation
des entrées par l'exécutable est la notion prouvée `SigmaWord` sur les mots. -/
theorem isSigmaWord_eq_isSigmaWordB (s : String) :
    isSigmaWord s = Mots.isSigmaWordB s.toList := by
  simp [isSigmaWord, Mots.isSigmaWordB, List.all_eq_true, decide_eq_true_eq,
    Bool.and_eq_true]

-- Contrôle d'axiomes du lemme-pont (audit des preuves, 2026-12-14) :
-- ce théorème vit hors de la bibliothèque `Mots` contrôlée par
-- `Mots/Axioms.lean` ; sa dépendance est imprimée au build de l'exécutable.
#print axioms isSigmaWord_eq_isSigmaWordB

/-- Charge un dictionnaire (un mot par ligne). Les lignes vides et celles qui
contiennent un caractère hors `a-z` sont exclues (contrat §10.4 de la
spécification) : le `Finset` obtenu est inclus dans `Σ*`. -/
def loadDict (path : String) : IO (Finset Word) := do
  let content ← IO.FS.readFile path
  let mut acc : Finset Word := ∅
  for line in content.splitOn "\n" do
    let t := line.trimAscii.toString
    if t ≠ "" && isSigmaWord t then
      acc := insert t.toList acc
  return acc

/-- Options de la ligne de commande. -/
structure Options where
  mot : String := ""
  dico : String := "../mots_fr.txt"
  minLen : Nat := 2
  strict : Bool := false
  deriving Repr

/-- Analyse des arguments : `mot`, `--dico F`, `--min N`, `--strict`. -/
def parseArgs (args : List String) : Except String Options :=
  let rec go : List String → Options → Except String Options
    | [], o => .ok o
    | "--dico" :: f :: rest, o =>
        if f.take 2 == "--" then .error "--dico attend un chemin de dictionnaire"
        else go rest { o with dico := f }
    | "--dico" :: [], _ => .error "--dico attend un chemin de dictionnaire"
    | "--min" :: n :: rest, o =>
        match n.toNat? with
        | some k => go rest { o with minLen := k }
        | none => .error s!"valeur invalide pour --min : {n}"
    | "--min" :: [], _ => .error "--min attend une valeur entière"
    | "--strict" :: rest, o => go rest { o with strict := true }
    | "--aide" :: _, _ =>
        .error "usage : mots_verifie <mot> [--dico FICHIER] [--min N] [--strict]"
    | "-h" :: _, _ =>
        .error "usage : mots_verifie <mot> [--dico FICHIER] [--min N] [--strict]"
    | a :: rest, o =>
        if o.mot.isEmpty then go rest { o with mot := a }
        else .error s!"argument inattendu : {a}"
  go args {}

/-- **Le contrôle interne ne peut pas échouer sur le chemin canonique**
(plan de certification de bout en bout, Phase 2) : la suite du moteur au
carburant utilisé par `main` est admissible (`optimal`) et tout chemin
admissible est accepté (`verifier_complete`). Le code 3 de `main` est
donc prouvé inatteignable sur ce chemin (hors incidents IO). -/
theorem verifier_best_canonical (D : Finset Word) (m : Nat) (start : Word) :
    verifier D m start
      (best D m ((insert start D).card - 1) start {start}) = true :=
  verifier_complete (optimal D m start).1

#print axioms verifier_best_canonical

/-- Point d'entrée. -/
def main (args : List String) : IO Unit := do
  match parseArgs args with
  | .error e =>
      IO.eprintln e
      IO.eprintln "usage : mots_verifie <mot> [--dico FICHIER] [--min N] [--strict]"
      IO.Process.exit 2
  | .ok o =>
      if o.minLen < 1 then
        IO.eprintln "--min doit être un entier supérieur ou égal à 1."
        IO.Process.exit 2
      -- Précedence figée (même contrat que `mots.py`, §10.10) : les
      -- validations sur les seuls arguments priment sur l'accès au fichier.
      if o.mot.isEmpty then
        IO.eprintln "usage : mots_verifie <mot> [--dico FICHIER] [--min N] [--strict]"
        IO.Process.exit 2
      if !isSigmaWord o.mot then
        IO.eprintln s!"« {o.mot} » n'est pas composé uniquement de lettres (a-z)."
        IO.Process.exit 2
      let start := o.mot.toList
      if start.length < o.minLen then
        IO.println s!"Mot hors domaine : sa longueur ({start.length}) est inferieure a la longueur minimale demandee ({o.minLen})."
        return
      let D ← try loadDict o.dico catch e => do
        IO.eprintln s!"Dictionnaire illisible : {o.dico} ({e})"
        IO.Process.exit 2
      if o.strict && start ∉ D then
        IO.eprintln s!"« {o.mot} » est absent du dictionnaire (option --strict)."
        IO.Process.exit 2
      IO.println s!"Dictionnaire : {o.dico} ({D.card} mots)"
      IO.println s!"Mot de depart : « {o.mot} » ({start.length} lettres)"
      let S := insert start D
      let t0 ← IO.monoMsNow
      let r := best D o.minLen (S.card - 1) start {start}
      let t1 ← IO.monoMsNow
      if verifier D o.minLen start r then
        IO.println ""
        let mut i : Nat := 1
        for w in r do
          IO.println s!"  {i}. {showWord w}"
          i := i + 1
        let dernier := (r.reverse.head?).getD []
        IO.println ""
        IO.println s!"Resultat : {r.length - 1} operation(s), de « {o.mot} » a « {showWord dernier} » ({dernier.length} lettre(s))."
        IO.println s!"Suite optimale exacte (aucun budget, aucun resultat tronque). [{t1 - t0} ms]"
      else
        IO.eprintln "ERREUR : la suite calculee n'est pas admissible."
        IO.Process.exit 3
