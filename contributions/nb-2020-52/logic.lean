import «contributions».«nb-2020-52».rules

namespace NB202052

def percentCheck (population : Nat) : Nat :=
  match population with
  | n => if n < 3000 then 65 else if n < 6000 then 55
         else if n < 16000 then 50 else if n < 50000 then 40 else 35
theorem percentCheck_correct (n : Nat) : percentCheck n = maximumPercent n := by
  rfl
example : maximumPercent 2999 = 65 := rfl
example : maximumPercent 3000 = 55 := rfl
example : maximumPercent 5999 = 55 := rfl
example : maximumPercent 6000 = 50 := rfl
example : maximumPercent 15999 = 50 := rfl
example : maximumPercent 16000 = 40 := rfl
example : maximumPercent 49999 = 40 := rfl
example : maximumPercent 50000 = 35 := rfl
theorem zeroCosts (n charge : Nat) (h : chargePermitted n 0 charge) : charge = 0 := by
  unfold chargePermitted at h
  omega

theorem served_cannot_be_excluded (s : Subunit) (h : validExclusion s)
    (served : s.receivesWater = true) : s.excluded = false := by
  cases he : s.excluded
  · rfl
  · have := h he
    simp [mayExcludePopulation, served] at this

theorem waterCostCheck_correct (x : CostKind) :
    waterCostCheck x = true ↔ waterCost x := by
  simp [waterCostCheck, waterCost, Bool.and_eq_true, Bool.or_eq_true, and_assoc, or_assoc]

end NB202052
