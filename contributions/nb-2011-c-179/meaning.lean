import «contributions».«nb-2011-c-179».logic

namespace NB2011C179

inductive ConventionFr where
  | annexeA
structure AnnexeFr where
  convention : ConventionFr
def conventionFr : ConventionFr := .annexeA
def annexeDe (c : ConventionFr) : AnnexeFr := ⟨c⟩
def versConvention : ConventionFr → Convention
  | .annexeA => .scheduleA

structure FaitsTestament where
  estTestament : Bool
  respecteRegles : AnnexeFr → Bool

def versFrancais (w : WillFacts) : FaitsTestament :=
  ⟨w.isWill, fun a => w.compliesWithAnnex ⟨versConvention a.convention⟩⟩

def testamentInternational (f : FaitsTestament) : Prop :=
  f.estTestament = true ∧ f.respecteRegles (annexeDe conventionFr) = true

theorem convention_bilingue : versConvention conventionFr = convention := rfl
theorem section1_bilingual (w : WillFacts) :
    internationalWill w ↔ testamentInternational (versFrancais w) := by
  rfl

end NB2011C179
