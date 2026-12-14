import Mots.Search

/-!
# Équivalence de la programmation dynamique de `mots.py` avec `best`

`mots.py` n'explore pas l'ensemble complet des mots visités : dans
`Jeu._meilleure(mot, vus)`, l'ensemble `vus` est **réinitialisé à `{suivant}`
après une suppression**, et seulement augmenté après une interversion. La
justification est que les mots visités à une longueur strictement supérieure
ne peuvent jamais réapparaître (les longueurs ne croissent jamais le long
d'un chemin).

Le présent fichier formalise exactement cet algorithme (`bestDP`) et prouve
qu'il calcule le même résultat que `best` : l'état réduit `seg` (visités du
segment courant, tous de la longueur du mot courant) suffit, précisément
sous l'invariant `SegInv seg full w` qui relie `seg` à l'ensemble complet
`full` de `best`. La preuve suit le même schéma que celle de `best`
(validité + domination par induction sur le carburant), avec l'invariant en
plus — l'ordre d'exploration des successeurs n'intervient pas, car le
résultat est caractérisé par domination mutuelle (`ge_antisymm`).

Portée exacte : ceci prouve la correction de **l'algorithme** de `mots.py`
(transposition fidèle du programme Python, transitions comprises). Que le
code Python exécuté implémente fidèlement `bestDP` relève de l'audit de code
et des tests différentiels exhaustifs — pas d'une preuve machine sur CPython
(voir `docs/trust-boundary.md`).
-/

namespace Mots

/-! ## Successeurs classés par opération -/

/-- Successeurs obtenus par interversion (même longueur). -/
def swapSuccs (D : Finset Word) (m : Nat) (w : Word) : List Word :=
  (successorsL D m w).filter fun v => decide (v.length = w.length)

/-- Successeurs obtenus par suppression (longueur diminuée d'exactement 1). -/
def delSuccs (D : Finset Word) (m : Nat) (w : Word) : List Word :=
  (successorsL D m w).filter fun v => decide (v.length + 1 = w.length)

theorem mem_swapSuccs {D : Finset Word} {m : Nat} {w v : Word} :
    v ∈ swapSuccs D m w ↔ Step D m w v ∧ v.length = w.length := by
  simp only [swapSuccs, List.mem_filter, decide_eq_true_eq]
  constructor
  · rintro ⟨hv, hlen⟩
    exact ⟨step_of_mem_successorsL hv, hlen⟩
  · rintro ⟨hstep, hlen⟩
    exact ⟨mem_successorsL_of_step hstep, hlen⟩

theorem mem_delSuccs {D : Finset Word} {m : Nat} {w v : Word} :
    v ∈ delSuccs D m w ↔ Step D m w v ∧ v.length + 1 = w.length := by
  simp only [delSuccs, List.mem_filter, decide_eq_true_eq]
  constructor
  · rintro ⟨hv, hlen⟩
    exact ⟨step_of_mem_successorsL hv, hlen⟩
  · rintro ⟨hstep, hlen⟩
    exact ⟨mem_successorsL_of_step hstep, hlen⟩

/-- Toute transition est soit une interversion (longueur conservée), soit une
suppression (longueur diminuée d'exactement 1) — et la dichotomie est celle
que suit `bestDP`. -/
theorem step_length_cases {D : Finset Word} {m : Nat} {a b : Word}
    (h : Step D m a b) :
    (b.length = a.length ∧ IntOp a b) ∨ (b.length + 1 = a.length ∧ SupOp a b) := by
  rcases h.1 with hsup | hint
  · obtain ⟨i, hi, rfl⟩ := hsup
    have hlen := delAt_length hi
    exact Or.inr ⟨by omega, ⟨i, hi, rfl⟩⟩
  · obtain ⟨i, j, hij, hj, hne, rfl⟩ := hint
    exact Or.inl ⟨swp_length (by omega) hj, ⟨i, j, hij, hj, hne, rfl⟩⟩

/-! ## L'algorithme à état réduit (miroir de `Jeu._meilleure`) -/

/-- Meilleure suite selon la DP à état réduit : après une interversion, le
visité courant grossit (`insert v vis`) ; après une suppression, il est
réinitialisé (`{v}`). L'ordre (interversions puis suppressions) et le repli
par `pick` sont ceux de `mots.py`. -/
def bestDP (D : Finset Word) (m : Nat) : Nat → Word → Finset Word → List Word
  | 0, w, _ => [w]
  | n + 1, w, vis =>
      let apresEchanges := ((swapSuccs D m w).filter fun v => decide (v ∉ vis)).foldl
        (fun acc v => pick acc (w :: bestDP D m n v (insert v vis))) [w]
      (delSuccs D m w).foldl
        (fun acc v => pick acc (w :: bestDP D m n v {v})) apresEchanges

theorem bestDP_zero (D : Finset Word) (m : Nat) (w : Word) (vis : Finset Word) :
    bestDP D m 0 w vis = [w] := rfl

theorem bestDP_succ (D : Finset Word) (m n : Nat) (w : Word) (vis : Finset Word) :
    bestDP D m (n + 1) w vis =
      (delSuccs D m w).foldl
        (fun acc v => pick acc (w :: bestDP D m n v {v}))
        (((swapSuccs D m w).filter fun v => decide (v ∉ vis)).foldl
          (fun acc v => pick acc (w :: bestDP D m n v (insert v vis))) [w]) := rfl

/-! ## Invariant de réduction d'état -/

/-- Invariant reliant l'état réduit `seg` (celui de la DP) à l'ensemble
complet `full` (celui de `best`) : le courant est visité, tous les mots de
`seg` ont la longueur du courant, et tout autre mot de `full` est
strictement plus long (donc inaccessible : les longueurs ne croissent
jamais le long d'un chemin). -/
def SegInv (seg full : Finset Word) (w : Word) : Prop :=
  seg ⊆ full ∧ w ∈ seg ∧
    (∀ x ∈ seg, x.length = w.length) ∧
    (∀ x ∈ full, x ∈ seg ∨ w.length < x.length)

theorem segInv_self (w : Word) : SegInv {w} {w} w := by
  refine ⟨Finset.Subset.refl _, Finset.mem_singleton_self _, ?_, ?_⟩
  · intro x hx
    rw [Finset.mem_singleton] at hx
    rw [hx]
  · intro x hx
    exact Or.inl hx

theorem segInv_insert_swap {seg full : Finset Word} {w v : Word}
    (hinv : SegInv seg full w) (hvlen : v.length = w.length) (hv : v ∉ seg) :
    SegInv (insert v seg) (insert v full) v := by
  obtain ⟨hsub, hwseg, hseglen, hfulllen⟩ := hinv
  refine ⟨Finset.insert_subset (Finset.mem_insert_self v full)
      (fun x hx => Finset.mem_insert_of_mem (hsub hx)), ?_, ?_, ?_⟩
  · exact Finset.mem_insert_self v seg
  · intro x hx
    rcases Finset.mem_insert.mp hx with rfl | hx
    · exact rfl
    · rw [hseglen x hx, hvlen]
  · intro x hx
    rcases Finset.mem_insert.mp hx with rfl | hx
    · exact Or.inl (Finset.mem_insert_self _ _)
    · rcases hfulllen x hx with hxseg | hxlen
      · exact Or.inl (Finset.mem_insert_of_mem hxseg)
      · exact Or.inr (by omega)

theorem segInv_del {seg full : Finset Word} {w v : Word}
    (hinv : SegInv seg full w) (hvlen : v.length + 1 = w.length) :
    SegInv {v} (insert v full) v := by
  obtain ⟨hsub, hwseg, hseglen, hfulllen⟩ := hinv
  refine ⟨?_, Finset.mem_singleton_self v, ?_, ?_⟩
  · intro x hx
    rw [Finset.mem_singleton] at hx
    rw [hx]
    exact Finset.mem_insert_self v full
  · intro x hx
    rw [Finset.mem_singleton] at hx
    rw [hx]
  · intro x hx
    rcases Finset.mem_insert.mp hx with rfl | hx
    · exact Or.inl (Finset.mem_singleton_self _)
    · rcases hfulllen x hx with hxseg | hxlen
      · exact Or.inr (by rw [hseglen x hxseg]; omega)
      · exact Or.inr (by omega)

theorem segInv_notMem_full_of_swap {seg full : Finset Word} {w v : Word}
    (hinv : SegInv seg full w) (hvlen : v.length = w.length) (hv : v ∉ seg) :
    v ∉ full := by
  intro hvfull
  rcases hinv.2.2.2 v hvfull with h | h
  · exact hv h
  · omega

theorem segInv_notMem_full_of_del {seg full : Finset Word} {w v : Word}
    (hinv : SegInv seg full w) (hvlen : v.length + 1 = w.length) :
    v ∉ full := by
  intro hvfull
  rcases hinv.2.2.2 v hvfull with h | h
  · have := hinv.2.2.1 v h
    omega
  · omega

/-! ## Validité de `bestDP` au sens de l'ensemble complet -/

theorem bestDP_valid {D : Finset Word} {m : Nat} {S : Finset Word} (hD : D ⊆ S) :
    ∀ (fuel : Nat) {w : Word} {seg full : Finset Word},
      SegInv seg full w → full ⊆ S → w ∈ S →
        Reach D m full w (bestDP D m fuel w seg)
  | 0, w, seg, full, hinv, _, _ => Reach.stop (hinv.1 hinv.2.1)
  | n + 1, w, seg, full, hinv, hfullS, hwS => by
      rw [bestDP_succ]
      have hwfull : w ∈ full := hinv.1 hinv.2.1
      have hstep1 : Reach D m full w
          (((swapSuccs D m w).filter fun v => decide (v ∉ seg)).foldl
            (fun acc v => pick acc (w :: bestDP D m n v (insert v seg))) [w]) := by
        refine foldl_preserve _ _ _ (Reach.stop hwfull) ?_ ?_
        · intro v hv
          rw [List.mem_filter] at hv
          obtain ⟨hvL, hvnot⟩ := hv
          obtain ⟨hstep, hlen⟩ := mem_swapSuccs.mp hvL
          have hvS : v ∈ S := hD hstep.2.1
          have hvseg : v ∉ seg := of_decide_eq_true hvnot
          exact Reach.more hwfull hstep (segInv_notMem_full_of_swap hinv hlen hvseg)
            (bestDP_valid hD n (segInv_insert_swap hinv hlen hvseg)
              (Finset.insert_subset hvS hfullS) hvS)
        · intro a b ha hb
          rcases pick_is_left_or_right a b with h | h <;> rw [h]
          exacts [ha, hb]
      refine foldl_preserve _ _ _ hstep1 ?_ ?_
      · intro v hv
        obtain ⟨hstep, hlen⟩ := mem_delSuccs.mp hv
        have hvS : v ∈ S := hD hstep.2.1
        exact Reach.more hwfull hstep (segInv_notMem_full_of_del hinv hlen)
          (bestDP_valid hD n (segInv_del hinv hlen)
            (Finset.insert_subset hvS hfullS) hvS)
      · intro a b ha hb
        rcases pick_is_left_or_right a b with h | h <;> rw [h]
        exacts [ha, hb]

/-! ## Optimalité de `bestDP` au sens de l'ensemble complet -/

theorem bestDP_dominates {D : Finset Word} {m : Nat} {S : Finset Word} (hD : D ⊆ S) :
    ∀ (fuel : Nat) {w : Word} {seg full : Finset Word} {q : List Word},
      SegInv seg full w → full ⊆ S → w ∈ S → full.card + fuel = S.card →
        Reach D m full w q → Ge (bestDP D m fuel w seg) q
  | 0, w, seg, full, q, hinv, hfullS, hwS, hfuel, hq => by
      cases hq with
      | stop _ => exact Or.inl (bestDP_zero D m w seg)
      | @more _ _ v rest _ hstep hv hr =>
          have hvS : v ∈ S := hD hstep.2.1
          have hle : (insert v full).card ≤ S.card :=
            Finset.card_le_card (Finset.insert_subset hvS hfullS)
          rw [Finset.card_insert_of_notMem hv] at hle
          omega
  | n + 1, w, seg, full, q, hinv, hfullS, hwS, hfuel, hq => by
      rw [bestDP_succ]
      cases hq with
      | stop _ => exact ge_trans (foldl_ge_init _ _ _) (foldl_ge_init _ _ _)
      | @more _ _ v rest _ hstep hv hr =>
          have hvS : v ∈ S := hD hstep.2.1
          have hcard : (insert v full).card + n = S.card := by
            rw [Finset.card_insert_of_notMem hv]
            omega
          rcases step_length_cases hstep with ⟨hlen, _⟩ | ⟨hlen, _⟩
          · -- Interversion : v est dans le premier repli, `seg` grossit.
            have hvseg : v ∉ seg := fun h => hv (hinv.1 h)
            have hIH := bestDP_dominates hD n (w := v) (seg := insert v seg)
              (full := insert v full) (q := rest)
              (segInv_insert_swap hinv hlen hvseg)
              (Finset.insert_subset hvS hfullS) hvS hcard hr
            have hmem : v ∈ (swapSuccs D m w).filter (fun v => decide (v ∉ seg)) := by
              rw [List.mem_filter]
              exact ⟨mem_swapSuccs.mpr ⟨hstep, hlen⟩, by
                rw [decide_eq_true_eq]; exact hvseg⟩
            exact ge_trans (foldl_ge_init _ _ _)
              (ge_trans (foldl_ge_mem _ _ _ v hmem) (ge_cons hIH))
          · -- Suppression : v est dans le second repli, `seg` est réinitialisé.
            have hIH := bestDP_dominates hD n (w := v) (seg := {v})
              (full := insert v full) (q := rest)
              (segInv_del hinv hlen)
              (Finset.insert_subset hvS hfullS) hvS hcard hr
            have hmem : v ∈ delSuccs D m w := mem_delSuccs.mpr ⟨hstep, hlen⟩
            exact ge_trans (foldl_ge_mem _ _ _ v hmem) (ge_cons hIH)

/-! ## Théorèmes principaux pour la DP -/

/-- Depuis le départ, la DP à état réduit est admissible et optimale au sens
de l'ensemble complet — exactement comme `best`. -/
theorem bestDP_optimal (D : Finset Word) (m : Nat) (start : Word) :
    PathFrom D m {start} start (bestDP D m ((insert start D).card - 1) start {start}) ∧
    ∀ q, PathFrom D m {start} start q →
      Ge (bestDP D m ((insert start D).card - 1) start {start}) q := by
  set S := insert start D with hS
  have hD : D ⊆ S := fun x hx => Finset.mem_insert_of_mem hx
  have hvis : ({start} : Finset Word) ⊆ S := by
    intro x hx
    rw [Finset.mem_singleton] at hx
    subst hx
    exact Finset.mem_insert_self _ _
  have hw : start ∈ S := Finset.mem_insert_self _ _
  have hcard : ({start} : Finset Word).card + (S.card - 1) = S.card := by
    rw [Finset.card_singleton]
    have : 0 < S.card := Finset.card_pos.mpr ⟨start, hw⟩
    omega
  refine ⟨(bestDP_valid hD _ (segInv_self start) hvis hw).toPath, ?_⟩
  intro q hq
  exact bestDP_dominates hD _ (segInv_self start) hvis hw hcard (PathFrom.toReach hq)

/-- **Équivalence des deux algorithmes** : à carburant suffisant égal, la DP
à état réduit de `mots.py` et l'exploration exhaustive de `best` renvoient
exactement la même suite. -/
theorem bestDP_eq_best (D : Finset Word) (m : Nat) (start : Word) :
    bestDP D m ((insert start D).card - 1) start {start} =
      best D m ((insert start D).card - 1) start {start} :=
  ge_antisymm ((bestDP_optimal D m start).2 _ (optimal D m start).1)
    ((optimal D m start).2 _ (bestDP_optimal D m start).1)

end Mots
