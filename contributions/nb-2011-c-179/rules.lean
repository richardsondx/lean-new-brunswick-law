import Std

namespace NB2011C179

/-- The Convention reproduced in Schedule A of the Act. -/
inductive Convention where
  | scheduleA
  deriving DecidableEq

structure Annex where
  convention : Convention

def annexTo (c : Convention) : Annex := ⟨c⟩
def convention : Convention := .scheduleA

structure WillFacts where
  isWill : Bool
  compliesWithAnnex : Annex → Bool

def internationalWill (w : WillFacts) : Prop :=
  w.isWill = true ∧ w.compliesWithAnnex (annexTo convention) = true

end NB2011C179
