import Std

namespace NB20213

inductive StandardSource where
  | regulation | code38 | otherCode
  deriving DecidableEq

def priority : StandardSource → StandardSource → StandardSource
  | .regulation, .code38 => .regulation
  | .code38, .regulation => .regulation
  | a, _ => a

def codeDivision (contextRequiresOtherwise : Bool) (explicitDivision : String) : String :=
  if contextRequiresOtherwise then explicitDivision else "B"

def effective (year month : Nat) : Prop :=
  year > 2021 ∨ (year = 2021 ∧ month ≥ 2)


-- Section 6 identifies the hierarchy. Detailed Schedule A standards are external inputs.
inductive CodeLevel where
  | part | «section» | subsection | article | sentence | clause | subclause
  deriving DecidableEq
def numberingExample : List (CodeLevel × String) :=
  [(.part, "1"), (.«section», "1.2"), (.subsection, "1.2.3"),
   (.article, "1.2.3.4"), (.sentence, "1.2.3.4.(5)"),
   (.clause, "1.2.3.4.(5)(a)"), (.subclause, "1.2.3.4.(5)(a)(i)")]
def prescribedForAccessibility (publicBuilding scheduleAStandard : Bool) : Prop :=
  publicBuilding = true ∧ scheduleAStandard = true

def frenchLevel : CodeLevel → String
  | .part => "partie"
  | .«section» => "section"
  | .subsection => "sous-section"
  | .article => "article"
  | .sentence => "paragraphe"
  | .clause => "alinéa"
  | .subclause => "sous-alinéa"

end NB20213
