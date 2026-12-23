import «contributions».«nb-2021-3».rules

namespace NB20213

theorem regulation_over_code : priority .code38 .regulation = .regulation := rfl
theorem default_division (s : String) : codeDivision false s = "B" := rfl
theorem contextual_division (s : String) : codeDivision true s = s := rfl
theorem commencement_month : effective 2021 2 := by
  exact Or.inr ⟨rfl, by decide⟩
theorem before_commencement : ¬ effective 2021 1 := by
  unfold effective
  omega

end NB20213
