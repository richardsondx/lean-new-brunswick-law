# Reproduce

## Fetch the source

`tools/fetch.py` downloads the titles index of the Acts and
Regulations of New Brunswick site (https://laws.gnb.ca/), builds
`src-data/catalogue.json`, and caches every instrument's full
HTML page, in English and in French, under `src-data/docs/`:

```
python3 tools/fetch.py all
```

Each instrument is one page per language
(`/en/showfulldoc/cs/<chapter>` and `/fr/showfulldoc/cs/<chapter>`
for Acts, `cr` for regulations). The two language versions carry
the same structural element ids. The fetch records the source
and retrieval date in `src-data/manifest.json`. The cached pages
under `src-data/` are not committed; `src-data/catalogue.json`
is not committed either. Everything in `Gen/` and `results/` was
generated from that cache.

## Generate

```
python3 tools/generate.py all
```

This parses the cached pages into `src-data/cache.json` (one
record per instrument per language) and a citation log
(`src-data/citations.json`, used by the measurement tools),
emits `NbLaw/Index.lean` and the `Gen/` shards (grouped by
language and type, size-capped), and writes `results/`
(counts.json, faults-internal.csv, faults-external.csv,
faults-defRefs.csv, duplicates.csv, divergences.csv,
table-refs.csv). `parse` and `emit` run the two halves
separately. The modelling rules are in MODEL.md.

After any generator change, the golden corpus must still pass:

```
python3 tools/check-golden.py
```

## Build

```
lake build NbLaw
sh tools/build-all.sh
```

`build-all.sh` builds the library first, then kernel-checks
every shard sequentially. Never run two builds at once; the
shards are checked one at a time on purpose. A shard that is
killed by memory can be re-run on its own:

```
lake env lean Gen/<shard>.lean
```

## Measurements

```
python3 tools/precision.py sample     # then judge the rows, then: score
python3 tools/measure_faults.py sheet # then judge, then: score
python3 tools/measure_inverse.py sheet
python3 tools/make_status.py          # writes results/status.json
```

The samples are seeded and reproducible; the seeds are in the
tools and in the results files. Verdict files
(results/*-verdicts.json) are written by the judge of each
measurement, not by the tools that draw the samples.
