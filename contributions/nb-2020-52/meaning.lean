import «contributions».«nb-2020-52».logic

namespace NB202052

/-- Article 3. Les plafonds suivent la population au dernier recensement officiel.
The percentage is an upper bound, and unserved subunits may be excluded. -/
def plafond (n : Nat) : Nat :=
  if n ≥ 50000 then 35 else if n ≥ 16000 then 40
  else if n ≥ 6000 then 50 else if n ≥ 3000 then 55 else 65
theorem article3_bilingual (n : Nat) : maximumPercent n = plafond n := by
  unfold maximumPercent plafond
  repeat' (first | omega | split)
example : plafond 3000 = 55 := rfl
example : plafond 50000 = 35 := rfl

end NB202052
