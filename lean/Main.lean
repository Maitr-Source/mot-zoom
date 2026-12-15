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

Le dictionnaire complet fait 85 574 mots : le chargement est rapide
(tri + déduplication consécutive, `loadFast`, prouvé égal aux
insertions de référence `loadPure` ; mesuré ~0,4 s sur `D_2` complet).
La recherche, elle, reste `best` sans mémoïsation : pour un mot donné,
passer la clôture atteignable (66 mots pour `amuserais`,
`python tools/closure.py`) donne le même optimum — théorème de
clôture `best_closureWords_eq` ci-dessous — en quelques secondes.
-/

open Mots

/-- Affiche un mot. -/
def showWord (w : Word) : String := String.ofList w

/-- Inversion de `showWord` : relire la chaîne affichée redonne le mot
(Phase 2 du plan de bout en bout : le format d'affichage est sans
ambiguïté). -/
theorem showWord_toList (w : Word) : (showWord w).toList = w := by
  simp [showWord]

/-- `showWord` est injectif : deux mots distincts ne s'affichent jamais
de la même façon. -/
theorem showWord_injective : Function.Injective showWord := by
  intro a b h
  have h' := congrArg String.toList h
  simpa [showWord_toList] using h'

/-- La longueur affichée est la longueur du mot. -/
theorem showWord_length (w : Word) : (showWord w).length = w.length := by
  simp [showWord]

#print axioms showWord_toList
#print axioms showWord_injective
#print axioms showWord_length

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

/-- Étape pure du chargement : ajoute la ligne si, après `trimAscii`,
elle est non vide et sur `a-z` (contrat §10.4). -/
def loadStep (acc : Finset Word) (line : String) : Finset Word :=
  if (decide (line.trimAscii.toString ≠ "") &&
      isSigmaWord line.trimAscii.toString) then
    insert line.trimAscii.toString.toList acc
  else acc

/-- **Noyau pur du chargement** (Phase 2 du plan de bout en bout) :
`loadDict` ne fait plus que lire le fichier puis appliquer cette
fonction au contenu — tout le parsing est pur et prouvable. Seul le
décodage UTF-8 opéré par `IO.FS.readFile` reste du runtime Lean
(hors preuve, comme le compilateur). -/
def loadPure (content : String) : Finset Word :=
  (content.splitOn "\n").foldl loadStep ∅

/-- **Contrat du chargement** (miroir de `parseDict_subset_sigma` pour
le chargeur de l'exécutable) : tout mot chargé est sur `a-z`. -/
theorem loadStep_subset_sigma {acc : Finset Word} {line : String}
    (hacc : ∀ w ∈ acc, SigmaWord w) :
    ∀ w ∈ loadStep acc line, SigmaWord w := by
  intro w hw
  unfold loadStep at hw
  by_cases hcond : (decide (line.trimAscii.toString ≠ "") &&
      isSigmaWord line.trimAscii.toString) = true
  · rw [if_pos hcond] at hw
    simp only [Bool.and_eq_true, decide_eq_true_eq] at hcond
    obtain ⟨-, hsigma⟩ := hcond
    rw [Finset.mem_insert] at hw
    cases hw with
    | inl hEq =>
        subst hEq
        apply isSigmaWordB_eq_true.mp
        rw [← isSigmaWord_eq_isSigmaWordB]
        exact hsigma
    | inr hwacc => exact hacc w hwacc
  · rw [if_neg hcond] at hw
    exact hacc w hw

theorem loadPure_subset_sigma (s : String) :
    ∀ w ∈ loadPure s, SigmaWord w := by
  have aux : ∀ (l : List String) (acc : Finset Word),
      (∀ w ∈ acc, SigmaWord w) → ∀ w ∈ l.foldl loadStep acc, SigmaWord w := by
    intro l
    induction l with
    | nil => intro acc hacc w hw; exact hacc w hw
    | cons line rest ih =>
        intro acc hacc w hw
        exact ih (loadStep acc line) (loadStep_subset_sigma hacc) w hw
  unfold loadPure
  exact aux _ ∅ (by simp)

#print axioms loadStep_subset_sigma
#print axioms loadPure_subset_sigma

/-- Mot issu d'une ligne du dictionnaire, en version `Option`
(Phase 5) : `some` exactement quand `loadStep` insère un mot. -/
def loadWordOfLine (line : String) : Option Word :=
  if (decide (line.trimAscii.toString ≠ "") &&
      isSigmaWord line.trimAscii.toString) then
    some line.trimAscii.toString.toList
  else none

theorem mem_loadStep_iff {acc : Finset Word} {line : String} {w : Word} :
    w ∈ loadStep acc line ↔ w ∈ acc ∨ loadWordOfLine line = some w := by
  unfold loadStep loadWordOfLine
  split_ifs with h
  · simp only [Finset.mem_insert, Option.some.injEq]
    exact ⟨fun hh => hh.elim (fun e => Or.inr e.symm) Or.inl,
      fun hh => hh.elim Or.inr (fun e => Or.inl e.symm)⟩
  · simp [h]

theorem mem_foldl_loadStep {lines : List String} {acc : Finset Word}
    {w : Word} :
    w ∈ lines.foldl loadStep acc ↔
      w ∈ acc ∨ ∃ line ∈ lines, loadWordOfLine line = some w := by
  induction lines generalizing acc with
  | nil => simp
  | cons a lines ih =>
      rw [List.foldl_cons, ih, mem_loadStep_iff]
      constructor
      · rintro ((hw | hw) | ⟨l, hl, hwl⟩)
        · exact Or.inl hw
        · exact Or.inr ⟨a, by simp, hw⟩
        · exact Or.inr ⟨l, List.mem_cons_of_mem _ hl, hwl⟩
      · rintro (hw | ⟨l, hl, hwl⟩)
        · exact Or.inl (Or.inl hw)
        · rw [List.mem_cons] at hl
          cases hl with
          | inl hl => exact Or.inl (Or.inr (hl ▸ hwl))
          | inr hl => exact Or.inr ⟨l, hl, hwl⟩

/-- Déduplication des éléments consécutivement égaux d'une liste de
mots : linéaire, et suffisante après tri (les doublons deviennent
adjacents). -/
def dedupConsec : List Word → List Word
  | [] => []
  | [x] => [x]
  | x :: y :: rest =>
      if x = y then dedupConsec (y :: rest)
      else x :: dedupConsec (y :: rest)

theorem mem_dedupConsec {l : List Word} {w : Word} :
    w ∈ dedupConsec l ↔ w ∈ l := by
  induction l with
  | nil => simp [dedupConsec]
  | cons x l ih =>
      cases l with
      | nil => simp [dedupConsec]
      | cons y rest =>
          by_cases hxy : x = y
          · subst hxy
            simp [dedupConsec, ih]
          · simp [dedupConsec, hxy, ih]

/-- Après tri, la déduplication consécutive ne laisse aucun doublon :
deux occurrences égales survivantes forceraient l'égalité de deux
voisins distincts gardés. -/
theorem nodup_dedupConsec_of_pairwise {l : List Word}
    (h : l.Pairwise (· ≤ ·)) : (dedupConsec l).Nodup := by
  induction l with
  | nil => simp [dedupConsec]
  | cons x l ih =>
      cases l with
      | nil => simp [dedupConsec]
      | cons y rest =>
          rw [List.pairwise_cons] at h
          obtain ⟨hxle, hyl⟩ := h
          by_cases hxy : x = y
          · subst hxy
            simpa [dedupConsec] using ih hyl
          · have hpair : (y :: rest).Pairwise (· ≤ ·) := hyl
            have hyl' : (y :: rest).Pairwise (· ≤ ·) := hyl
            rw [List.pairwise_cons] at hyl'
            obtain ⟨hyle, -⟩ := hyl'
            simp only [dedupConsec, if_neg hxy]
            rw [List.nodup_cons]
            constructor
            · intro hxmem
              rw [mem_dedupConsec, List.mem_cons] at hxmem
              cases hxmem with
              | inl hEq => exact hxy hEq
              | inr hxrest =>
                  exact hxy (le_antisymm
                    (hxle y (by simp)) (hyle x hxrest))
            · exact ih hpair

/-- **Chargeur rapide** (Phase 5) : les mots des lignes sont collectés
en liste, triés (`mergeSort`), dédupliqués consécutivement, puis
emballés en `Finset` avec la preuve `Nodup` ci-dessus — là où
`loadPure` insère chaque mot dans le `Finset` (coût quadratique sur le
dictionnaire complet). -/
def loadFastWords (content : String) : List Word :=
  dedupConsec
    (((content.splitOn "\n").filterMap loadWordOfLine).mergeSort (· ≤ ·))

def loadFast (content : String) : Finset Word :=
  ⟨↑(loadFastWords content),
    Multiset.coe_nodup.mpr
      (nodup_dedupConsec_of_pairwise (List.pairwise_mergeSort' _ _))⟩

theorem mem_loadFast {s : String} {w : Word} :
    w ∈ loadFast s ↔
      ∃ line ∈ s.splitOn "\n", loadWordOfLine line = some w := by
  have hperm : w ∈
        ((s.splitOn "\n").filterMap loadWordOfLine).mergeSort (· ≤ ·) ↔
      w ∈ (s.splitOn "\n").filterMap loadWordOfLine :=
    (List.mergeSort_perm _ _).mem_iff
  simp [loadFast, loadFastWords, mem_dedupConsec, hperm,
    List.mem_filterMap]

/-- **Le chargeur rapide est prouvé égal au chargeur de référence**
`loadPure` : même `Finset`, sans les insertions quadratiques. -/
theorem loadFast_eq_loadPure (s : String) : loadFast s = loadPure s := by
  ext w
  simp [mem_loadFast, loadPure, mem_foldl_loadStep]

#print axioms mem_dedupConsec
#print axioms nodup_dedupConsec_of_pairwise
#print axioms loadFast_eq_loadPure

/-- Charge un dictionnaire (un mot par ligne) : lecture du fichier,
puis le noyau pur rapide `loadFast`, prouvé égal à `loadPure`
(`loadFast_eq_loadPure`). Les lignes vides et celles qui
contiennent un caractère hors `a-z` sont exclues (contrat §10.4 de la
spécification) : le `Finset` obtenu est inclus dans `Σ*`. -/
def loadDict (path : String) : IO (Finset Word) := do
  let content ← IO.FS.readFile path
  return loadFast content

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

/-- Caractérisations de `parseArgs` (Phase 2) : les branches de la
fonction d'analyse qui structurent le contrat §10.10, prouvées par
réduction. Le parsing complet (toute liste d'arguments) reste à
caractériser exhaustivement. -/
theorem parseArgs_nil : parseArgs [] = .ok {} := rfl

theorem parseArgs_dico_sans_valeur :
    parseArgs ["--dico"] = .error "--dico attend un chemin de dictionnaire" := rfl

theorem parseArgs_min_sans_valeur :
    parseArgs ["--min"] = .error "--min attend une valeur entière" := rfl

theorem parseArgs_aide :
    parseArgs ["--aide"] =
      .error "usage : mots_verifie <mot> [--dico FICHIER] [--min N] [--strict]" := rfl

theorem parseArgs_mot_seul :
    parseArgs ["chien"] = .ok { mot := "chien" } := rfl

#print axioms parseArgs_nil
#print axioms parseArgs_dico_sans_valeur
#print axioms parseArgs_mot_seul

/-- **Pré-contrôle pur des arguments** (Phase 2 du plan de bout en
bout) : première tranche de `runPure`. Reproduit *dans le même ordre*
les validations de `main` qui ne touchent pas au fichier (précédence
figée §10.10) : `--min` invalide → mot absent → mot hors `a-z` →
hors domaine (code 0 signalé) → `ok` (chargement autorisé). -/
inductive Precheck where
  | minLenInvalide
  | motAbsent
  | motHorsAlphabet
  | horsDomaine
  | ok
  deriving DecidableEq, Repr

/-- Décision pure de précedence, avant tout accès fichier. -/
def precheck (o : Options) : Precheck :=
  if o.minLen < 1 then .minLenInvalide
  else if o.mot.isEmpty then .motAbsent
  else if !isSigmaWord o.mot then .motHorsAlphabet
  else if o.mot.toList.length < o.minLen then .horsDomaine
  else .ok

/-- Le chargement est autorisé exactement dans le domaine de la
spécification (§10.2/§10.10) : `minLen ≥ 1`, mot non vide sur `a-z`,
longueur au moins `minLen`. -/
theorem precheck_ok_iff {o : Options} :
    precheck o = .ok ↔
      1 ≤ o.minLen ∧ o.mot.isEmpty = false ∧ isSigmaWord o.mot = true ∧
        o.minLen ≤ o.mot.toList.length := by
  unfold precheck
  by_cases h1 : o.minLen < 1 <;> by_cases h2 : o.mot.isEmpty = true <;>
    by_cases h3 : isSigmaWord o.mot = true <;>
    by_cases h4 : o.mot.toList.length < o.minLen <;> simp_all <;> omega

/-- Branche `--min` invalide : caractérisation exacte. -/
theorem precheck_minLenInvalide_iff {o : Options} :
    precheck o = .minLenInvalide ↔ o.minLen < 1 := by
  unfold precheck
  by_cases h1 : o.minLen < 1
  · simp [h1]
  · simp only [h1, if_false]
    split_ifs <;> simp_all

/-- Branche hors domaine : elle n'est atteinte que si toutes les
validations d'erreur précédentes passent (précédence §10.10). -/
theorem precheck_horsDomaine_iff {o : Options} :
    precheck o = .horsDomaine ↔
      1 ≤ o.minLen ∧ o.mot.isEmpty = false ∧ isSigmaWord o.mot = true ∧
        o.mot.toList.length < o.minLen := by
  unfold precheck
  by_cases h1 : o.minLen < 1 <;> by_cases h2 : o.mot.isEmpty = true <;>
    by_cases h3 : isSigmaWord o.mot = true <;>
    by_cases h4 : o.mot.toList.length < o.minLen <;> simp_all <;> omega

#print axioms precheck_ok_iff
#print axioms precheck_minLenInvalide_iff
#print axioms precheck_horsDomaine_iff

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

/-! ## Clôture atteignable (Phase 5 du plan de bout en bout)

Restreindre le dictionnaire aux mots atteignables depuis le départ ne
change pas l'optimum : tout chemin admissible ne visite que des mots
atteignables (lemme de préfixe sur `Reach`), et réciproquement tout
chemin sur la clôture est un chemin sur le dictionnaire. C'est le
théorème qui relie formellement l'usage de `tools/closure.py` (tests,
exemple de référence) au moteur sur dictionnaire complet. -/

/-- Tout trucage d'un chemin `Reach` est encore un chemin `Reach`
(préfixe se terminant au mot visé). -/
theorem reach_exists_prefix {D : Finset Word} {m : Nat} :
    ∀ {vis : Finset Word} {w : Word} {q : List Word},
      Reach D m vis w q → ∀ {x : Word}, x ∈ q →
        ∃ p, Reach D m vis w p ∧ x ∈ p ∧ p <+: q := by
  intro vis w q h
  induction h with
  | @stop vis w hw =>
      intro x hx
      have hxw : x = w := List.mem_singleton.mp hx
      exact ⟨[w], Reach.stop hw, List.mem_singleton.mpr hxw, ⟨[], by simp⟩⟩
  | @more vis w v rest hw hstep hv hr ih =>
      intro x hx
      rw [List.mem_cons] at hx
      cases hx with
      | inl hxw =>
          exact ⟨[w], Reach.stop hw, List.mem_singleton.mpr hxw, ⟨rest, by simp⟩⟩
      | inr hxrest =>
          obtain ⟨p, hpReach, hxp, hpPre⟩ := ih hxrest
          obtain ⟨p', hpEq⟩ : ∃ t, p = v :: t := by
            have hh := hpReach.head
            cases p with
            | nil => simp at hh
            | cons b p' =>
                have hbv : b = v := Option.some.inj hh
                subst hbv
                exact ⟨p', rfl⟩
          subst hpEq
          refine ⟨w :: v :: p', Reach.more hw hstep hv hpReach,
            List.mem_cons_of_mem _ hxp, ?_⟩
          obtain ⟨t, ht⟩ := hpPre
          exact ⟨t, by rw [List.cons_append, ht]⟩

/-- La clôture atteignable de `start` dans `D` : les mots de `D`
apparaissant sur un chemin admissible depuis `start`. -/
noncomputable def closureWords (D : Finset Word) (m : Nat) (start : Word) :
    Finset Word :=
  @Finset.filter Word (fun w => ∃ q, PathFrom D m {start} start q ∧ w ∈ q)
    (fun w => Classical.propDecidable _) D

theorem mem_closureWords {D : Finset Word} {m : Nat} {start w : Word} :
    w ∈ closureWords D m start ↔
      w ∈ D ∧ ∃ q, PathFrom D m {start} start q ∧ w ∈ q := by
  simp [closureWords, Finset.mem_filter]

theorem closureWords_subset {D : Finset Word} {m : Nat} {start : Word} :
    closureWords D m start ⊆ D :=
  fun _ hw => (mem_closureWords.mp hw).1

theorem step_mono_dict {C D : Finset Word} (hCD : C ⊆ D) {m : Nat} {a b : Word}
    (h : Step C m a b) : Step D m a b :=
  ⟨h.1, hCD h.2.1, h.2.2⟩

theorem isChain_step_mono {C D : Finset Word} (hCD : C ⊆ D) {m : Nat} :
    ∀ {l : List Word}, l.IsChain (Step C m) → l.IsChain (Step D m)
  | [], _ => List.IsChain.nil
  | [_], _ => List.IsChain.singleton _
  | a :: b :: rest, h => by
      obtain ⟨hstep, hchain⟩ := List.isChain_cons_cons.mp h
      exact List.IsChain.cons_cons (step_mono_dict hCD hstep)
        (isChain_step_mono hCD hchain)

theorem pathFrom_mono_dict {C D : Finset Word} (hCD : C ⊆ D) {m : Nat}
    {start : Word} {q : List Word} (h : PathFrom C m {start} start q) :
    PathFrom D m {start} start q :=
  ⟨h.1, h.2.1, h.2.2.1, h.2.2.2.1, isChain_step_mono hCD h.2.2.2.2⟩

/-- Tout chemin admissible sur `D` est admissible sur la clôture :
ses mots de queue sont dans `D` (cibles de transitions) et atteignables
(préfixe du chemin). -/
theorem pathFrom_closureWords {D : Finset Word} {m : Nat} {start : Word}
    {q : List Word} (hq : PathFrom D m {start} start q) :
    PathFrom (closureWords D m start) m {start} start q := by
  have hq0 := hq
  obtain ⟨hvis, hhead, hnodup, htail, hchain⟩ := hq
  have hreach : ∀ x ∈ q, ∃ p, PathFrom D m {start} start p ∧ x ∈ p := by
    intro x hx
    obtain ⟨p, hpR, hxp, -⟩ := reach_exists_prefix (PathFrom.toReach hq0) hx
    exact ⟨p, reach_iff_pathFrom.mp hpR, hxp⟩
  have hne_start : ∀ x ∈ q.tail, x ≠ start := by
    intro x hx hxstart
    cases q with
    | nil => simp at hhead
    | cons w rest =>
        have hw : w = start := by simpa using hhead
        subst hw
        subst hxstart
        exact (List.nodup_cons.mp hnodup).1 hx
  have htailC : ∀ x ∈ q.tail, x ∈ closureWords D m start := by
    intro x hx
    have hxq : x ∈ q := List.mem_of_mem_tail hx
    obtain ⟨a, -, hxD, -⟩ := exists_step_of_mem_tail hchain hx
    exact mem_closureWords.mpr ⟨hxD, hreach x hxq⟩
  have aux : ∀ {l : List Word}, l.IsChain (Step D m) →
      (∀ x ∈ l.tail, x ∈ closureWords D m start) →
      l.IsChain (Step (closureWords D m start) m) := by
    intro l
    induction l with
    | nil =>
        intro _ _
        exact List.IsChain.nil
    | cons a l ih =>
        intro hc ht
        cases l with
        | nil => exact List.IsChain.singleton _
        | cons b rest =>
            obtain ⟨hstep, hcrest⟩ := List.isChain_cons_cons.mp hc
            have hbC : b ∈ closureWords D m start := ht b (by simp)
            refine List.IsChain.cons_cons ⟨hstep.1, hbC, hstep.2.2⟩ (ih hcrest ?_)
            intro x hx
            exact ht x (List.mem_cons_of_mem _ hx)
  exact ⟨hvis, hhead, hnodup, htail, aux hchain htailC⟩

/-- **Théorème de clôture** : optimiser sur la clôture atteignable
rend exactement la même suite que sur le dictionnaire complet (aux
carburants canoniques respectifs). -/
theorem best_closureWords_eq (D : Finset Word) (m : Nat) (start : Word) :
    best (closureWords D m start) m
        ((insert start (closureWords D m start)).card - 1) start {start}
      = best D m ((insert start D).card - 1) start {start} := by
  have hPath : PathFrom D m {start} start
      (best (closureWords D m start) m
        ((insert start (closureWords D m start)).card - 1) start {start}) :=
    pathFrom_mono_dict closureWords_subset (optimal _ m start).1
  exact eq_best_of_dominates hPath
    (fun r hr => (optimal _ m start).2 r (pathFrom_closureWords hr))

#print axioms best_closureWords_eq

/-- Corps du programme (coquille IO autour du moteur prouvé et du
noyau pur `precheck`/`loadPure`). -/
def mainIO (args : List String) : IO Unit := do
  match parseArgs args with
  | .error e =>
      IO.eprintln e
      IO.eprintln "usage : mots_verifie <mot> [--dico FICHIER] [--min N] [--strict]"
      IO.Process.exit 2
  | .ok o =>
      match precheck o with
      | .minLenInvalide =>
          IO.eprintln "--min doit être un entier supérieur ou égal à 1."
          IO.Process.exit 2
      | .motAbsent =>
          IO.eprintln "usage : mots_verifie <mot> [--dico FICHIER] [--min N] [--strict]"
          IO.Process.exit 2
      | .motHorsAlphabet =>
          IO.eprintln s!"« {o.mot} » n'est pas composé uniquement de lettres (a-z)."
          IO.Process.exit 2
      | .horsDomaine =>
          IO.println s!"Mot hors domaine : sa longueur ({o.mot.toList.length}) est inferieure a la longueur minimale demandee ({o.minLen})."
          return
      | .ok =>
          let start := o.mot.toList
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

/-- Point d'entrée : toute exception IO non interceptée plus bas
(stdout fermé, erreur d'écriture…) devient un échec bruyant de code 3
(Phase 2 : aucun traceback hors contrat). Les `IO.Process.exit`
internes terminent le processus et ne sont pas interceptés par ce
`catch`. -/
def main (args : List String) : IO Unit := do
  try
    mainIO args
  catch e =>
    try IO.eprintln s!"ERREUR : echec d'entree/sortie ({e})."
    catch _ => pure ()
    IO.Process.exit 3
