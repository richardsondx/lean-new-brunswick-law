import «contributions».«nb-2005-18».rules

namespace NB200518

def eligible (x : HousingFacts) : Prop := housingCriteria x ∧ ¬ excluded x
def deadlineForSubsection8 (year : Nat) := (year - 1, 12, 31)
theorem application_deadline (year : Nat) :
    deadlineForSubsection8 year = priorDeadline year := rfl
theorem exclusion_blocks (x : HousingFacts) (h : excluded x) : ¬ eligible x := by
  intro e
  exact e.2 h
theorem year_deadlines (year : Nat) :
    approvedYearDeadline year = (year, 12, 31) := rfl

theorem subsection8_date (year : Nat) :
    meetsDeadline .subsection4_1_8 year (deadlineForSubsection8 year) := rfl
theorem subsection10_date (year : Nat) :
    meetsDeadline .subsection4_1_10 year (approvedYearDeadline year) := rfl
theorem each_exclusion_blocks (x : HousingFacts)
    (h : x.nursingHome = true ∨ x.specialCareHome = true ∨ x.supervisedResidence = true) :
    ¬ eligible x := exclusion_blocks x h

end NB200518
