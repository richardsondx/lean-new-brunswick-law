import «contributions».«nb-2005-18».logic

namespace NB200518

/-- Articles 3–5. Critères d’admissibilité, exclusions et délais.
The excluded care facilities remain excluded even if organizational criteria hold. -/
def logementAdmissible (x : HousingFacts) : Prop := ¬ excluded x ∧ housingCriteria x
theorem article3_5_bilingual (x : HousingFacts) :
    eligible x ↔ logementAdmissible x := by
  constructor
  · intro h
    exact ⟨h.2, h.1⟩
  · intro h
    exact ⟨h.2, h.1⟩
theorem nursing_home_excluded (x : HousingFacts) (h : x.nursingHome = true) :
    ¬ logementAdmissible x := by
  intro e
  exact e.1 (Or.inl h)
example : deadlineForSubsection8 2025 = (2024, 12, 31) := rfl
example : approvedYearDeadline 2025 = (2025, 12, 31) := rfl

-- Article 3(h)-(i) concerns disposition on dissolution after liabilities.
def dispositionConforme (x : HousingFacts) : Prop :=
  x.onDissolution = true → x.residualToSimilarNBHousing = true ∧ x.noResidualToMembers = true
theorem dissolution_bilingue (x : HousingFacts) (h : logementAdmissible x) :
    dispositionConforme x := h.2.2.2.2.2.2.2.2.2.2

end NB200518
