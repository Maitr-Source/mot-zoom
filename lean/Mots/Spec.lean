import Mots.Search
import Mots.DP

/-!
# Pont entre le modèle Lean et la spécification mathématique

Ce fichier ferme formellement trois écarts relevés par l'audit (phase 1) :

* **Domaine** (`SpecPath`, `pathFrom_iff_specPath`) : la spécification exige
  `|start| ≥ m` et `m ≤ |x|` pour **tous** les mots du chemin, y compris le
  départ. Sous cette hypothèse de domaine, `SpecPath` coïncide avec
  `PathFrom`. Sans elle, `PathFrom` est plus permissif (le chemin `[start]`
  court est admis par le modèle).
* **Alphabet** (`SigmaWord`) : si le départ et le dictionnaire ne contiennent
  que des lettres `a-z`, tous les mots d'un chemin admissible aussi ; et
  l'ordre lexicographique de Lean, restreint à `a-z`, est celui de la
  spécification (`sigma_lex_iff`, par les valeurs des `Char`).
 * **Unicité** (`eq_best_of_dominates`) : une suite admissible qui domine
   toutes les autres est nécessairement celle que `best` calcule.
 * **Cas limites** (`best_short_start`, `pathFrom_short_start_eq`,
   `best_empty_dict`) : hors domaine (`|start| < m`) ou dictionnaire vide,
   aucun successeur n'existe ; le résultat du modèle est exactement
   `[start]`, et c'est le seul chemin admissible du modèle. La garde
   « hors domaine » des CLI signale ce cas sans prétendre à un optimum
   de la spécification (qui n'existe pas : `[start]` n'est pas un
   `SpecPath` quand `|start| < m`).
-/

namespace Mots

/-! ## Chemins au sens de la spécification -/

/-- Chemin admissible au sens de `docs/specification.md` §5.1 : départ en
tête, sans répétition, queue dans le dictionnaire, **tous** les mots de
longueur au moins `m`, transitions valides. -/
def SpecPath (D : Finset Word) (m : Nat) (start : Word) (q : List Word) : Prop :=
  q.head? = some start ∧ q.Nodup ∧ (∀ x ∈ q.tail, x ∈ D) ∧
    (∀ x ∈ q, m ≤ x.length) ∧ q.IsChain (Step D m)

/-- Sous l'hypothèse de domaine `m ≤ |start|`, les deux notions coïncident. -/
theorem pathFrom_iff_specPath {D : Finset Word} {m : Nat} {start : Word}
    {q : List Word} (hstart : m ≤ start.length) :
    PathFrom D m {start} start q ↔ SpecPath D m start q := by
  constructor
  · intro h
    obtain ⟨-, hhead, hnodup, htail, hchain⟩ := h
    obtain ⟨a, t, rfl⟩ := List.exists_cons_of_ne_nil
      (show q ≠ [] from by rintro rfl; simp at hhead)
    have ha : a = start := by simpa using hhead
    subst a
    have hr := PathFrom.toReach ⟨Finset.mem_singleton_self _, rfl, hnodup, htail, hchain⟩
    refine ⟨rfl, hnodup, ?_, ?_, hchain⟩
    · intro x hx
      have hxmem : x ∈ insert start D :=
        hr.mem x (List.mem_of_mem_tail hx)
      rcases Finset.mem_insert.mp hxmem with rfl | hxD
      · exact absurd hx (List.nodup_cons.mp hnodup).1
      · exact hxD
    · intro x hx
      rcases List.mem_cons.mp hx with rfl | hxt
      · exact hstart
      · exact hr.length_ge x hxt
  · intro h
    obtain ⟨hhead, hnodup, htailD, _, hchain⟩ := h
    obtain ⟨a, t, rfl⟩ := List.exists_cons_of_ne_nil
      (show q ≠ [] from by rintro rfl; simp at hhead)
    have ha : a = start := by simpa using hhead
    subst a
    refine ⟨Finset.mem_singleton_self _, rfl, hnodup, ?_, hchain⟩
    intro x hx
    simp only [List.tail_cons, Finset.mem_singleton]
    intro hxs
    exact (List.nodup_cons.mp hnodup).1 (hxs ▸ hx)

/-- L'optimalité de `best` au sens de la spécification, sous `m ≤ |start|`. -/
theorem optimal_spec (D : Finset Word) (m : Nat) (start : Word)
    (hstart : m ≤ start.length) :
    SpecPath D m start (best D m ((insert start D).card - 1) start {start}) ∧
    ∀ q, SpecPath D m start q →
      Ge (best D m ((insert start D).card - 1) start {start}) q := by
  refine ⟨(pathFrom_iff_specPath hstart).mp (optimal D m start).1, ?_⟩
  intro q hq
  exact (optimal D m start).2 q ((pathFrom_iff_specPath hstart).mpr hq)

/-- Variante stricte : si `start ∈ D`, tout chemin strictement admissible est
un `SpecPath`, donc l'optimum ordinaire est aussi l'optimum strict. -/
theorem optimal_strict (D : Finset Word) (m : Nat) (start : Word)
    (hstart : m ≤ start.length) (_hD : start ∈ D) {q : List Word}
    (hq : SpecPath D m start q) :
    Ge (best D m ((insert start D).card - 1) start {start}) q :=
  (optimal_spec D m start hstart).2 q hq

/-- Unicité : une suite admissible qui en domine toutes les autres est celle
que `best` calcule. -/
theorem eq_best_of_dominates {D : Finset Word} {m : Nat} {start : Word}
    {q : List Word} (hq : PathFrom D m {start} start q)
    (hdom : ∀ r, PathFrom D m {start} start r → Ge q r) :
    q = best D m ((insert start D).card - 1) start {start} :=
  ge_antisymm (hdom _ (optimal D m start).1) ((optimal D m start).2 q hq)

/-! ## Alphabet `a-z` -/

/-- Mot sur l'alphabet `Σ = {a, …, z}`. -/
def SigmaWord (w : Word) : Prop := ∀ c ∈ w, 'a' ≤ c ∧ c ≤ 'z'

theorem Reach.sigmaWord {D : Finset Word} {m : Nat} {vis : Finset Word}
    {w : Word} {q : List Word} (h : Reach D m vis w q)
    (hw : SigmaWord w) (hD : ∀ x ∈ D, SigmaWord x) :
    ∀ x ∈ q, SigmaWord x := by
  intro x hx
  rcases Finset.mem_insert.mp (h.mem x hx) with rfl | hxD
  · exact hw
  · exact hD x hxD

theorem sigmaWord_tail {c : Char} {ws : Word} (h : SigmaWord (c :: ws)) :
    SigmaWord ws :=
  fun c' hc => h c' (List.mem_cons_of_mem c hc)

/-- L'ordre des caractères est celui de leurs valeurs (points de code) :
sur `a-z`, c'est l'ordre alphabétique de la spécification. -/
theorem char_lt_iff_val {c d : Char} : (c < d) ↔ c.val < d.val := Iff.rfl

/-- L'ordre lexicographique des listes de caractères coïncide, sur `Σ*`, avec
l'ordre lexicographique spécifié (comparaison des suites de points de code). -/
theorem sigma_lex_iff {a b : Word} (ha : SigmaWord a) (hb : SigmaWord b) :
    (a < b) ↔ (a.map Char.val < b.map Char.val) := by
  induction a generalizing b with
  | nil =>
      cases b with
      | nil => simp
      | cons y ys => simp
  | cons x xs ih =>
      cases b with
      | nil => simp
      | cons y ys =>
          have hxs : SigmaWord xs := sigmaWord_tail ha
          have hys : SigmaWord ys := sigmaWord_tail hb
          simp only [List.map_cons]
          -- Fait clé : à têtes distinctes, `Lex` se réduit à la comparaison des têtes.
          have key : ∀ {α : Type} [LT α] {a b : α} {l₁ l₂ : List α}, a ≠ b →
              (List.Lex (· < ·) (a :: l₁) (b :: l₂) ↔ a < b) := by
            intro α _ a b l₁ l₂ hab
            constructor
            · intro h
              cases h with
              | rel hlt => exact hlt
              | cons _ => exact absurd rfl hab
            · intro h
              exact List.Lex.rel h
          have valinj : Function.Injective Char.val := by
            intro a b h
            cases a
            cases b
            subst h
            rfl
          by_cases hxy : x = y
          · subst hxy
            exact List.lex_cons_iff.trans ((ih hxs hys).trans List.lex_cons_iff.symm)
          · have keyN : List.Lex (· < ·) (x.val :: xs.map Char.val)
                (y.val :: ys.map Char.val) ↔ x.val < y.val :=
              key (fun h => hxy (valinj h))
            constructor
            · intro h
              exact keyN.mpr ((key hxy).mp h)
            · intro h
              exact (key hxy).mpr (keyN.mp h)

/-! ## Cas limites : aucun successeur possible

Une transition ne fait jamais croître la longueur (suppression : −1 ;
interversion : =). Donc si `|w| < m`, aucune cible admissible
(`|cible| ≥ m`) n'est atteignable depuis `w` : `best` s'arrête
immédiatement, quel que soit le carburant. Même phénomène si `D = ∅`. -/

/-- Une transition ne fait jamais croître la longueur du mot. -/
theorem step_length_le {D : Finset Word} {m : Nat} {a b : Word}
    (h : Step D m a b) : b.length ≤ a.length := by
  rcases h.1 with hsup | hint
  · obtain ⟨i, hi, rfl⟩ := hsup
    rw [delAt_length hi]
    exact Nat.sub_le _ _
  · obtain ⟨i, j, hij, hj, -, rfl⟩ := hint
    rw [swp_length (by omega) hj]

/-- Sans successeur calculable, `best` renvoie `[w]`, pour tout carburant. -/
theorem best_eq_self_of_no_successors {D : Finset Word} {m : Nat} (fuel : Nat)
    {w : Word} {vis : Finset Word} (h : successorsL D m w = []) :
    best D m fuel w vis = [w] := by
  cases fuel with
  | zero => rfl
  | succ _ => simp [best_succ, h]

/-- Départ trop court (`|w| < m`) : aucun successeur, `best` renvoie `[w]`. -/
theorem best_short_start {D : Finset Word} {m : Nat} (fuel : Nat)
    {w : Word} {vis : Finset Word} (h : w.length < m) :
    best D m fuel w vis = [w] := by
  apply best_eq_self_of_no_successors
  cases hs : successorsL D m w with
  | nil => rfl
  | cons v _ =>
      exfalso
      have hv : v ∈ successorsL D m w := by
        rw [hs]; exact List.mem_cons_self
      have hstep := step_of_mem_successorsL hv
      have hm := hstep.2.2
      have hle := step_length_le hstep
      omega

/-- Corollaire au carburant canonique de `optimal`. -/
theorem best_short_start_canonical {D : Finset Word} {m : Nat} {start : Word}
    (h : start.length < m) :
    best D m ((insert start D).card - 1) start {start} = [start] :=
  best_short_start _ h

/-- La DP à état réduit a le même comportement hors domaine au carburant
canonique, via `bestDP_eq_best`. -/
theorem bestDP_short_start_canonical {D : Finset Word} {m : Nat} {start : Word}
    (h : start.length < m) :
    bestDP D m ((insert start D).card - 1) start {start} = [start] := by
  rw [bestDP_eq_best]
  exact best_short_start_canonical h

/-- Hors domaine, `[start]` est le **seul** chemin admissible du modèle :
le comportement d'échec est ainsi entièrement caractérisé. -/
theorem pathFrom_short_start_eq {D : Finset Word} {m : Nat} {start : Word}
    {q : List Word} (h : start.length < m)
    (hq : PathFrom D m {start} start q) : q = [start] := by
  have hr := hq.toReach
  cases hr with
  | stop _ => rfl
  | @more _ _ _ _ _ hstep _ _ =>
      exfalso
      have hm := hstep.2.2
      have hle := step_length_le hstep
      omega

/-- Dictionnaire vide : aucun successeur, `best` renvoie `[w]`. -/
theorem best_empty_dict {m : Nat} (fuel : Nat) {w : Word} {vis : Finset Word} :
    best (∅ : Finset Word) m fuel w vis = [w] := by
  apply best_eq_self_of_no_successors
  cases hs : successorsL (∅ : Finset Word) m w with
  | nil => rfl
  | cons v _ =>
      exfalso
      have hv : v ∈ successorsL (∅ : Finset Word) m w := by
        rw [hs]; exact List.mem_cons_self
      have hvD := (step_of_mem_successorsL hv).2.1
      simp at hvD

/-! ## Contrat d'entrée : prédicat `a-z` calculable et parsing du dictionnaire

Les deux chargeurs (Python `charger_dictionnaire`, Lean `loadDict`) mettent
en œuvre le même contrat sur les lignes déjà normalisées : ne garder que
les mots sur `Σ = {a..z}` de longueur au moins `m`, les doublons étant
fusionnés par le `Finset`/`set`. La normalisation `ν` elle-même (NFD,
catégorie `Mn`, casse) dépend des données Unicode de l'interpréteur et
n'est pas formalisable raisonnablement ici : elle est spécifiée en
`docs/specification.md` §10.4 et testée. Ce qui est formalisé ci-dessous
est le contrat que les entrées doivent satisfaire après `ν`. -/

/-- Test calculable « mot sur `a-z` », pendant exécutable de `SigmaWord`
(celui que `Main.isSigmaWord` applique aux chaînes). -/
def isSigmaWordB (w : Word) : Bool :=
  w.all fun c => decide ('a' ≤ c ∧ c ≤ 'z')

theorem isSigmaWordB_eq_true {w : Word} :
    isSigmaWordB w = true ↔ SigmaWord w := by
  simp [isSigmaWordB, SigmaWord]

/-- Parsing d'un dictionnaire déjà normalisé : sélection des lignes sur
`Σ` de longueur au moins `m`, doublons fusionnés par le `Finset` — le
contrat commun des deux chargeurs, au niveau du modèle. -/
def parseDict (lines : List Word) (m : Nat) : Finset Word :=
  (lines.filter fun w => isSigmaWordB w && decide (m ≤ w.length)).toFinset

theorem mem_parseDict {lines : List Word} {m : Nat} {w : Word} :
    w ∈ parseDict lines m ↔ w ∈ lines ∧ SigmaWord w ∧ m ≤ w.length := by
  simp [parseDict, isSigmaWordB_eq_true]

/-- Tout mot produit par `parseDict` est sur `Σ`… -/
theorem parseDict_subset_sigma {lines : List Word} {m : Nat} :
    ∀ w ∈ parseDict lines m, SigmaWord w :=
  fun w hw => (mem_parseDict.mp hw).2.1

/-- …et de longueur au moins `m` : un dictionnaire parsé est donc dans le
domaine de la spécification (tous les mots `≥ m`, queue dans `D`). -/
theorem parseDict_length_ge {lines : List Word} {m : Nat} :
    ∀ w ∈ parseDict lines m, m ≤ w.length :=
  fun w hw => (mem_parseDict.mp hw).2.2

/-- Corollaire groupé domaine + alphabet : sous `|start| ≥ m`, départ et
dictionnaire sur `Σ`, la suite calculée est un `SpecPath` dont **tous**
les mots sont sur `Σ` et de longueur au moins `m`. -/
theorem optimal_spec_sigma (D : Finset Word) (m : Nat) (start : Word)
    (hstart : m ≤ start.length) (hSigmaStart : SigmaWord start)
    (hSigmaD : ∀ x ∈ D, SigmaWord x) :
    SpecPath D m start (best D m ((insert start D).card - 1) start {start}) ∧
    ∀ x ∈ best D m ((insert start D).card - 1) start {start},
      SigmaWord x ∧ m ≤ x.length := by
  have hopt := optimal D m start
  have hreach := hopt.1.toReach
  obtain ⟨hpath, -⟩ := optimal_spec D m start hstart
  refine ⟨hpath, ?_⟩
  set r := best D m ((insert start D).card - 1) start {start} with hr_def
  obtain ⟨hhead, -, -, -, -⟩ := hpath
  obtain ⟨a, t, hr_eq⟩ := List.exists_cons_of_ne_nil
    (show r ≠ [] from by
      intro hr0; rw [hr0] at hhead; simp at hhead)
  rw [hr_eq] at hhead hreach
  have ha : a = start := by simpa using hhead
  subst ha
  intro x hx
  rw [hr_eq, List.mem_cons] at hx
  rcases hx with rfl | hx
  · exact ⟨hSigmaStart, hstart⟩
  · exact ⟨hreach.sigmaWord hSigmaStart hSigmaD x (List.mem_cons_of_mem _ hx),
      hreach.length_ge x (by simpa using hx)⟩

end Mots
