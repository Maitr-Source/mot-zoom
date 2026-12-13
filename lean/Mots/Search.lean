import Mots.Basic
import Mots.Order

/-!
# Algorithme exact et preuve d'optimalité

`best D m fuel w vis` explore tous les chemins admissibles depuis l'état
`(vis, w)` sur au plus `fuel` pas, et renvoie le meilleur au sens de `Ge`
(départage D4).

Les successeurs sont **engendrés** à partir du mot courant (`successorsL`) :
on énumère les suppressions et les échanges possibles, puis on ne garde que
ceux qui sont au dictionnaire et assez longs. Cela évite de parcourir tout le
dictionnaire, et c'est cette énumération qui est comparée à `mots.py`.

Aucun `sorry`, aucun axiome ajouté (voir `Mots/Axioms.lean`).
-/

namespace Mots

/-! ## Énumération calculable des successeurs -/

/-- Tous les mots obtenus en retirant une lettre. -/
def deletions (w : Word) : List Word :=
  (List.range w.length).map fun i => delAt w i

/-- Tous les mots obtenus en échangeant deux positions (y compris les
échanges inutiles : positions égales, lettres égales). -/
def swaps (w : Word) : List Word :=
  (List.range w.length).flatMap fun i =>
    (List.range w.length).map fun j => swp w i j

/-- Tous les candidats engendrés à partir de `w`. -/
def candidates (w : Word) : List Word := deletions w ++ swaps w

/-- Successeurs calculables : candidats qui satisfont `stepB`. -/
def successorsL (D : Finset Word) (m : Nat) (w : Word) : List Word :=
  (candidates w).filter fun v => stepB D m w v

theorem mem_deletions {w v : Word} :
    v ∈ deletions w ↔ ∃ i, i < w.length ∧ v = delAt w i := by
  simp only [deletions, List.mem_map, List.mem_range]
  constructor
  · rintro ⟨i, hi, rfl⟩; exact ⟨i, hi, rfl⟩
  · rintro ⟨i, hi, rfl⟩; exact ⟨i, hi, rfl⟩

theorem mem_swaps {w v : Word} :
    v ∈ swaps w ↔ ∃ i j, i < w.length ∧ j < w.length ∧ v = swp w i j := by
  simp only [swaps, List.mem_flatMap, List.mem_map, List.mem_range]
  constructor
  · rintro ⟨i, hi, j, hj, rfl⟩; exact ⟨i, j, hi, hj, rfl⟩
  · rintro ⟨i, j, hi, hj, rfl⟩; exact ⟨i, hi, j, hj, rfl⟩

theorem mem_deletions_of_supOp {w v : Word} (h : SupOp w v) : v ∈ deletions w := by
  obtain ⟨i, hi, rfl⟩ := h
  exact mem_deletions.mpr ⟨i, hi, rfl⟩

theorem mem_swaps_of_intOp {w v : Word} (h : IntOp w v) : v ∈ swaps w := by
  obtain ⟨i, j, hij, hj, -, rfl⟩ := h
  exact mem_swaps.mpr ⟨i, j, by omega, hj, rfl⟩

/-- Un successeur calculable est un mot atteignable en une transition. -/
theorem step_of_mem_successorsL {D : Finset Word} {m : Nat} {w v : Word}
    (h : v ∈ successorsL D m w) : Step D m w v :=
  stepB_iff.mp (List.mem_filter.mp h).2

/-- Inversement, tout mot atteignable en une transition est engendré. -/
theorem mem_successorsL_of_step {D : Finset Word} {m : Nat} {w v : Word}
    (h : Step D m w v) : v ∈ successorsL D m w := by
  rw [successorsL, List.mem_filter]
  refine ⟨?_, stepB_iff.mpr h⟩
  rcases h.1 with hsup | hint
  · exact List.mem_append_left _ (mem_deletions_of_supOp hsup)
  · exact List.mem_append_right _ (mem_swaps_of_intOp hint)

/-! ## Algorithme -/

/-- Meilleure suite depuis l'état `(vis, w)`, avec au plus `fuel` pas.

On parcourt les successeurs de `w` qui ne sont pas déjà visités, et l'on
compare `[w]` (s'arrêter) à `w :: best … v (insert v vis)` (continuer). -/
def best (D : Finset Word) (m : Nat) : Nat → Word → Finset Word → List Word
  | 0, w, _ => [w]
  | n + 1, w, vis =>
      ((successorsL D m w).filter fun v => decide (v ∉ vis)).foldl
        (fun acc v => pick acc (w :: best D m n v (insert v vis))) [w]

theorem best_zero (D : Finset Word) (m : Nat) (w : Word) (vis : Finset Word) :
    best D m 0 w vis = [w] := rfl

theorem best_succ (D : Finset Word) (m n : Nat) (w : Word) (vis : Finset Word) :
    best D m (n + 1) w vis =
      ((successorsL D m w).filter fun v => decide (v ∉ vis)).foldl
        (fun acc v => pick acc (w :: best D m n v (insert v vis))) [w] := rfl

/-! ## Lemmes génériques sur le repli (`foldl`) avec `pick` -/

theorem foldl_preserve {P : List Word → Prop} (l : List Word)
    (g : Word → List Word) (init : List Word) (h0 : P init)
    (hstep : ∀ v ∈ l, P (g v)) (hpick : ∀ a b, P a → P b → P (pick a b)) :
    P (l.foldl (fun acc v => pick acc (g v)) init) := by
  induction l generalizing init with
  | nil => simpa using h0
  | cons v vs ih =>
      simp only [List.foldl_cons]
      exact ih _ (hpick _ _ h0 (hstep v (by simp)))
        (fun u hu => hstep u (by simp [hu]))

theorem foldl_ge_init (l : List Word) (g : Word → List Word) (init : List Word) :
    Ge (l.foldl (fun acc v => pick acc (g v)) init) init := by
  induction l generalizing init with
  | nil => exact Or.inl rfl
  | cons v vs ih =>
      simp only [List.foldl_cons]
      exact ge_trans (ih (pick init (g v))) (ge_pick_left _ _)

theorem foldl_ge_mem (l : List Word) (g : Word → List Word) (init : List Word)
    (v : Word) (hv : v ∈ l) :
    Ge (l.foldl (fun acc v => pick acc (g v)) init) (g v) := by
  induction l generalizing init with
  | nil => simp at hv
  | cons a as ih =>
      simp only [List.foldl_cons]
      rcases List.mem_cons.mp hv with hva | hv'
      · rw [hva]
        exact ge_trans (foldl_ge_init as g (pick init (g a))) (ge_pick_right _ _)
      · exact ih (pick init (g a)) hv'

/-! ## Validité -/

theorem best_valid {D : Finset Word} {m : Nat} {S : Finset Word} (hD : D ⊆ S) :
    ∀ (fuel : Nat) {w : Word} {vis : Finset Word}, vis ⊆ S → w ∈ S → w ∈ vis →
      Reach D m vis w (best D m fuel w vis)
  | 0, w, vis, _, _, hwvis => Reach.stop hwvis
  | n + 1, w, vis, hvis, hw, hwvis => by
      rw [best_succ]
      refine foldl_preserve _ _ _ (Reach.stop hwvis) ?_ ?_
      · intro v hv
        rw [List.mem_filter] at hv
        obtain ⟨hvL, hvnot⟩ := hv
        have hstep : Step D m w v := step_of_mem_successorsL hvL
        have hvS : v ∈ S := hD hstep.2.1
        exact Reach.more hwvis hstep (of_decide_eq_true hvnot)
          (best_valid hD n (w := v) (vis := insert v vis)
            (Finset.insert_subset hvS hvis) hvS (Finset.mem_insert_self _ _))
      · intro a b ha hb
        rcases pick_is_left_or_right a b with h | h <;> rw [h]
        exacts [ha, hb]

/-! ## Optimalité -/

theorem best_dominates {D : Finset Word} {m : Nat} {S : Finset Word} (hD : D ⊆ S) :
    ∀ (fuel : Nat) {w : Word} {vis : Finset Word} {q : List Word},
      vis ⊆ S → w ∈ S → w ∈ vis → vis.card + fuel = S.card →
      Reach D m vis w q → Ge (best D m fuel w vis) q
  | 0, w, vis, q, hvis, hw, hwvis, hfuel, hq => by
      cases hq with
      | stop _ => exact Or.inl (best_zero D m w vis)
      | @more _ _ v rest _ hstep hv hr =>
          have hvS : v ∈ S := hD hstep.2.1
          have hle : (insert v vis).card ≤ S.card :=
            Finset.card_le_card (Finset.insert_subset hvS hvis)
          rw [Finset.card_insert_of_notMem hv] at hle
          omega
  | n + 1, w, vis, q, hvis, hw, hwvis, hfuel, hq => by
      cases hq with
      | stop _ => exact foldl_ge_init _ _ _
      | @more _ _ v rest _ hstep hv hr =>
          rw [best_succ]
          have hvS : v ∈ S := hD hstep.2.1
          have hins : insert v vis ⊆ S := Finset.insert_subset hvS hvis
          have hmem : v ∈ (successorsL D m w).filter (fun v => decide (v ∉ vis)) := by
            rw [List.mem_filter]
            exact ⟨mem_successorsL_of_step hstep, by
              rw [decide_eq_true_eq]; exact hv⟩
          have hcard : (insert v vis).card + n = S.card := by
            rw [Finset.card_insert_of_notMem hv]
            omega
          have hIH := best_dominates hD n (w := v) (vis := insert v vis) (q := rest)
            hins hvS (Finset.mem_insert_self _ _) hcard hr
          exact ge_trans (foldl_ge_mem _ _ _ v hmem) (ge_cons hIH)

/-- **Théorème principal** : depuis `start`, avec le dictionnaire `D` et la
longueur minimale `m`, la suite calculée est admissible et aucune suite
admissible ne lui est préférée au sens du départage D4. -/
theorem optimal (D : Finset Word) (m : Nat) (start : Word) :
    PathFrom D m {start} start (best D m ((insert start D).card - 1) start {start}) ∧
    ∀ q, PathFrom D m {start} start q →
      Ge (best D m ((insert start D).card - 1) start {start}) q := by
  set S := insert start D with hS
  have hD : D ⊆ S := fun x hx => Finset.mem_insert_of_mem hx
  have hvis : ({start} : Finset Word) ⊆ S := by
    intro x hx
    rw [Finset.mem_singleton] at hx
    subst hx
    exact Finset.mem_insert_self _ _
  have hw : start ∈ S := Finset.mem_insert_self _ _
  have hwvis : start ∈ ({start} : Finset Word) := Finset.mem_singleton_self _
  have hcard : ({start} : Finset Word).card + (S.card - 1) = S.card := by
    rw [Finset.card_singleton]
    have : 0 < S.card := Finset.card_pos.mpr ⟨start, hw⟩
    omega
  refine ⟨(best_valid hD _ hvis hw hwvis).toPath, ?_⟩
  intro q hq
  exact best_dominates hD _ hvis hw hwvis hcard (PathFrom.toReach hq)

/-- Corollaire : la suite calculée est de **longueur maximale** parmi toutes les
suites admissibles. C'est la formulation directe de « maximum de longueur,
pas seulement chemin maximal ». -/
theorem optimal_longest (D : Finset Word) (m : Nat) (start : Word)
    {q : List Word} (hq : PathFrom D m {start} start q) :
    q.length ≤ (best D m ((insert start D).card - 1) start {start}).length :=
  Ge.length_le ((optimal D m start).2 q hq)

end Mots
