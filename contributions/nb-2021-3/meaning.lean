import «contributions».«nb-2021-3».logic

namespace NB20213

/-- Articles 4–5. Les normes du règlement remplacent celles de la section 3.8.
References default to Division B, subject to context. -/
def normePrioritaire : StandardSource := .regulation
theorem article5_bilingual :
    priority .regulation .code38 = normePrioritaire := rfl
theorem article4_bilingual (s : String) : codeDivision false s = "B" := rfl
theorem article4_context (s : String) : codeDivision true s = s := rfl

theorem sentence_paragraphe : frenchLevel .sentence = "paragraphe" := rfl
theorem clause_alinea : frenchLevel .clause = "alinéa" := rfl
theorem subclause_sous_alinea : frenchLevel .subclause = "sous-alinéa" := rfl

end NB20213
