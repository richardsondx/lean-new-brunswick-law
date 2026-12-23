import Std

namespace NB202052

def maximumPercent (population : Nat) : Nat :=
  if population < 3000 then 65 else if population < 6000 then 55
  else if population < 16000 then 50 else if population < 50000 then 40 else 35

def chargePermitted (population costs charge : Nat) : Prop :=
  charge * 100 ≤ costs * maximumPercent population

structure CostKind where
  purchase : Bool
  supply : Bool
  pumping : Bool
  distribution : Bool
  propertyTax : Bool
  attributableDebt : Bool
  treatment : Bool
  wastewater : Bool
  billing : Bool
  depreciation : Bool
  receivablesAllowance : Bool
  administration : Bool

def waterCost (x : CostKind) : Prop :=
  (x.purchase = true ∨ x.supply = true ∨ x.pumping = true ∨ x.distribution = true ∨
   x.propertyTax = true ∨ x.attributableDebt = true) ∧
  x.treatment = false ∧ x.wastewater = false ∧ x.billing = false ∧
  x.depreciation = false ∧ x.receivablesAllowance = false ∧ x.administration = false


-- Section 3(2) permits separate calculation when multiple systems operate.
structure SystemCharge where
  servedPopulation : Nat
  waterCosts : Nat
  charge : Nat
def systemPermitted (s : SystemCharge) : Prop :=
  chargePermitted s.servedPopulation s.waterCosts s.charge
def totalCharge (systems : List SystemCharge) : Nat :=
  (systems.map SystemCharge.charge).sum
def separateCalculation (multipleSystems : Bool) (systems : List SystemCharge) : Prop :=
  multipleSystems = true ∧ ∀ s ∈ systems, systemPermitted s
def mayExcludePopulation (receivesWater : Bool) : Prop := receivesWater = false

structure Subunit where
  population : Nat
  receivesWater : Bool
  excluded : Bool
def validExclusion (s : Subunit) : Prop := s.excluded = true → mayExcludePopulation s.receivesWater
def includedPopulation (s : Subunit) : Nat := if s.excluded then 0 else s.population
def censusPopulation (units : List Subunit) : Nat := (units.map includedPopulation).sum
def validCharge (units : List Subunit) (costs charge : Nat) : Prop :=
  (∀ s ∈ units, validExclusion s) ∧ chargePermitted (censusPopulation units) costs charge

end NB202052
