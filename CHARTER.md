# Steward charter: Lean New Brunswick Law

## Approved scope

Build the structure and reference-proof layers for New Brunswick Acts and regulations from the official Queen's Printer source:

- Current consolidated Acts and regulations, with English and French treated from the start as equally authoritative sources.
- Structural records for instruments, sections, subdivisions, parts and schedules.
- Position-based cross-reference checks proved in Lean for each instrument, sharded under `Gen/`.
- Generated fault lists for dangling references, duplicate section designations within a part/schedule context, named chapters absent from the index, and English/French structural differences.
- No rules layer.

Source content may be published only under the official reproduction terms recorded in `LICENSE-NOTE.md`. The repo is not an official source.

## Completion record

Completion requires a source-driven generator, a hand-written golden corpus by an author separate from the generator, an independent verifier, a separate model audit from raw official source, and a judge. Lean uses core Lean only, pinned to 4.23.0 / Lake 5.0.0, with no Mathlib, `sorry`, or `native_decide`. Shards are checked sequentially.

The run is complete only when the generated results and counts are committed, every instrument and both languages in scope are represented, all shards pass, independent verification and model audit pass, a judge records a verdict, and CI is green on the pushed HEAD.

## Run record

- Claim: https://github.com/richardsondx/lean-canadian-law/issues/246
- Public repository created: https://github.com/richardsondx/lean-new-brunswick-law
- Source licence gate: passed; see `LICENSE-NOTE.md`.
- Current state: the starter repository was pushed on 2026-12-11 (commit aaddea5). The full build run started 2026-12-12 under Richardson's order of that date, with branding matching the other provincial repos.
