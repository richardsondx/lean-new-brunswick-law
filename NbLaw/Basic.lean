/-!
# NbLaw.Basic: core types for formalised New Brunswick law

Mirrors the shape of the federal build (`lean-canadian-law`,
CaLaw.Basic), the Ontario build (`lean-ontario-law`, OnLaw.Basic)
and the Manitoba build (`lean-manitoba-law`, MbLaw.Basic): the law
as plain Lean values, faults as data, checks as decidable functions
whose results are proved in the generated shards. Core Lean only,
no Mathlib.

One difference from the Manitoba source is stated plainly: Manitoba
Laws publishes HTML with no structural ids. The New Brunswick site
(laws.gnb.ca) publishes each instrument as Arbortext HTML whose
elements carry structural ids (`se:<label>`, `se:<label>-ss:<n>`,
`se:<label>-p<n>:<letter>`, `se:<label>-df:<slug>`, `sc-nb:<n>` for
schedules), identical in the English and French versions. Structure
in these values is read from those ids. Cross-references are
extracted from the text and from the site's own hyperlinks by the
patterns documented in the generator and in MODEL.md. The Lean
theorems prove the fault lists are exact for the extracted data;
the extraction itself is code, and its measured precision is
reported in results/precision.json.
-/

namespace NbLaw

/-- One numbered subdivision inside a section.
    Encoded as `"kind:label"`, for example `"ss:(1)"` for a subsection,
    `"p:(a)"` for a paragraph, `"def:<term>"` for a definition.
    Kinds: ss, p, sp, cl, scl, def. -/
abbrev Sub := String

/-- One section of an instrument.
    `ctx` is `"body"` or `"schN"` for the Nth schedule context.
    Schedules restart numbering at 1, so a section's identity is the
    pair (ctx, label), never the label alone. -/
structure Section where
  ctx : String
  label : String
  subs : List Sub
  deriving DecidableEq, Repr

/-- One consolidated instrument (statute or regulation) as structural
    data. Cross-references are (site, target, position) triples.
    The position is the target's place in the list it must be found
    in: the instrument's own section identities ((context, label)
    pairs) for `internalRefs`, the same language's instrument index
    for `externalRefs`, the instrument's defined terms for `defRefs`.
    A target that is not in its list carries the length of the list
    as its position, which is out of range.
    - `internalRefs`: references to a section of this instrument.
    - `externalRefs`: references naming another instrument; the
      target is that instrument's index entry (its chapter code for
      an Act, its regulation number for a regulation) when the name
      resolves, or the name as written when it does not.
    - `defRefs`: "definition of ..." references; the target is the
      term named.
    Keeping the position beside the target lets the kernel check
    resolution with one list lookup and one string comparison per
    reference. The scan form (search the whole list per reference)
    ran out of memory in the federal build on its largest
    instruments; the position form checks the same facts and
    finishes.
    A site is `"ctx:label"` of the citing section, or `"frontmatter"`
    for references before the first section. -/
structure Instr where
  chapter : String
  title : String
  sections : List Section
  defs : List String
  internalRefs : List (String × String × Nat)
  externalRefs : List (String × String × Nat)
  defRefs : List (String × String × Nat)
  deriving DecidableEq, Repr

/-- The list of section identities of an instrument: (ctx, label)
    pairs, in document order. -/
def sectionIds (i : Instr) : List (String × String) :=
  i.sections.map fun s => (s.ctx, s.label)

/-- The characters before the first colon. Written over
    `List Char` with structural recursion on purpose:
    `String.splitOn` does not reduce in the kernel, so a
    `decide` proof can never unfold it. -/
def beforeColon : List Char → List Char
  | [] => []
  | ':' :: _ => []
  | c :: rest => c :: beforeColon rest

/-- The characters after the first colon, if there is one. -/
def afterColon : List Char → Option (List Char)
  | [] => none
  | ':' :: rest => some rest
  | _ :: rest => afterColon rest

/-- The context a reference site belongs to: `"body"` for the
    front matter, else the part of the site before the colon. -/
def siteCtx (site : String) : String :=
  if site = "frontmatter" then "body"
  else String.mk (beforeColon site.toList)

/-- The (context, label) pair a reference target names: a target
    recorded as `"schN:label"` names its context (a citation that
    names a schedule); any other target is in the citing
    section's own context. -/
def targetPair (site target : String) : String × String :=
  match afterColon target.toList with
  | some rest => (String.mk (beforeColon target.toList),
                  String.mk rest)
  | none => (siteCtx site, target)

/-- Internal references that point at no section of this instrument
    in the context they name: schedules restart numbering, so the
    position carried by the reference must hold exactly the
    (context, label) pair it names. An empty list is a pass.
    Proved per instrument in the shards. -/
def internalFaults (i : Instr) : List (String × String) :=
  let ids := sectionIds i
  i.internalRefs.filterMap fun r =>
    if ids.get? r.2.2 == some (targetPair r.1 r.2.1) then none
    else some (r.1, r.2.1)

/-- External references that do not resolve against the New
    Brunswick instrument index of the same language: the index
    position carried by the reference must hold exactly the entry
    it names. A name that resolves to no instrument carries the
    raw name as its target and an out-of-range position, so it is
    always a fault here. Proved per instrument in the shards. The
    generator assigns the index; this check proves the assignment
    right or wrong against the index itself, in Lean. -/
def externalFaults (chapters : List String) (i : Instr) : List (String × String) :=
  i.externalRefs.filterMap fun r =>
    if chapters.get? r.2.2 == some r.2.1 then none else some (r.1, r.2.1)

/-- Definition references whose term is not defined in this same
    instrument: the position carried by the reference must hold
    exactly the term it names in the instrument's defined-term
    list. A term defined in another instrument (for example the
    enabling Act of a regulation) is a fault here by design:
    this check is local scope only. Proved per instrument. -/
def defRefFaults (i : Instr) : List (String × String) :=
  i.defRefs.filterMap fun r =>
    if i.defs.get? r.2.2 == some r.2.1 then none else some (r.1, r.2.1)

end NbLaw
