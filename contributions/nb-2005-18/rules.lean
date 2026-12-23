import Std

namespace NB200518

structure HousingFacts where
  nonprofitCompany : Bool
  nonprofitCooperative : Bool
  lowIncomeHousing : Bool
  belowMarket : Bool
  noMemberGain : Bool
  profitsPromoteObjects : Bool
  noMemberIncome : Bool
  noRemunerationExceptExpenses : Bool
  reasonableExpensesOnly : Bool
  noDirectorProfit : Bool
  residualToSimilarNBHousing : Bool
  noResidualToMembers : Bool
  onDissolution : Bool
  nursingHome : Bool
  specialCareHome : Bool
  supervisedResidence : Bool

def housingCriteria (x : HousingFacts) : Prop :=
  (x.nonprofitCompany = true ∨ x.nonprofitCooperative = true) ∧
  x.lowIncomeHousing = true ∧ x.belowMarket = true ∧ x.noMemberGain = true ∧
  x.profitsPromoteObjects = true ∧ x.noMemberIncome = true ∧
  x.noRemunerationExceptExpenses = true ∧ x.reasonableExpensesOnly = true ∧ x.noDirectorProfit = true ∧
  (x.onDissolution = true → x.residualToSimilarNBHousing = true ∧ x.noResidualToMembers = true)

def excluded (x : HousingFacts) : Prop :=
  x.nursingHome = true ∨ x.specialCareHome = true ∨ x.supervisedResidence = true

def priorDeadline (year : Nat) := (year - 1, 12, 31)
def approvedYearDeadline (year : Nat) := (year, 12, 31)


-- Sections 3–6. The dates are calendar tuples, with the year supplied by the caller.
def section4_1Applies (x : HousingFacts) : Prop := ¬ excluded x
def organizationQualifies (x : HousingFacts) : Prop := housingCriteria x
def deemedCommencement (sectionNo : Nat) : Option (Nat × Nat × Nat) :=
  if sectionNo = 3 ∨ sectionNo = 5 then some (2005, 1, 1) else none

-- Section 4 supplies dates for the two distinct statutory purposes.
inductive DeadlinePurpose where
  | subsection4_1_8 | subsection4_1_10
def deadline (purpose : DeadlinePurpose) (year : Nat) : Nat × Nat × Nat :=
  match purpose with
  | .subsection4_1_8 => priorDeadline year
  | .subsection4_1_10 => approvedYearDeadline year
def meetsDeadline (purpose : DeadlinePurpose) (year : Nat) (date : Nat × Nat × Nat) : Prop :=
  date = deadline purpose year

end NB200518
