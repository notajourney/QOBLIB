# QOBLib → Reproducible QUBO Embedding Dataset
**Research working snapshot — 22 October 2026**  
**Repository baseline:** QOBLib commit `2b400f43` (as reported at the start of reconnaissance)

## 1. Objective and scope
Transform pre-generated QOBLib QUBO archives into a traceable dataset of correctly interpreted logical problems, repeatable embedding experiments and reusable mappings for future D-Wave quantum-annealing experiments. The final objective is **not** simply a collection of files: it is a benchmark suite whose reported results can be interpreted, audited and compared.

**Current scope:** use already-generated QUBOs. No new mathematical reformulations, no actual QPU jobs yet, and no major refactor of the existing Q_Opt solver-benchmark framework.

## 2. Transformation pipeline and evidence gates

| Stage | Transformation / key question | Acceptance evidence | Status |
|---|---|---|---|
| 0. Source reconnaissance | Clone QOBLib, inspect models and provenance | Identified source version and actual QUBO archive layouts | Done |
| 1. Lossless extraction | Compressed `.qs.xz` → organized `.qs` dataset | 433 extracted/verified, original files preserved, 0 conflicts/errors | Done |
| 2. Raw interpretation | `.qs` text → structured header, coefficients and offset | Parser checks dimensions, count, indices, duplicates, finite nonzero values | Done for 433 |
| 3. Inventory / audit | Parsed files → instance-level and family-level statistics | 433-row inventory; 4-family aggregate; flags for unresolved semantics | Baseline done; audit continues |
| 4. Semantic qualification | Which objective and matrix convention does each file encode? | Evidence for conversion rules, unknowns explicitly flagged, sample numerical equivalence tests | In progress / open |
| 5. Logical graphs | QUBO → complete logical interaction graphs | All declared variables kept; edges correspond to nonzero off-diagonal pairs; graph invariants checked | Planned |
| 6. Embedding experiments | Graph × topology × preset × repeated attempts | Per-attempt outcomes, runtime, chain statistics, target identity, saved valid mappings | Planned |
| 7. Candidate curation | Experimental results → reproducible embedding shortlist | Explicit candidate criteria; reusable verified mapping and provenance | Planned |
| 8. Actual QPU confirmation | Idealized candidates → real hardware connectivity and QPU solving | Processor-specific working-graph validation; QPU reports | Later (mid-November experiments) |

**An important distinction:** passing an early gate does not imply passing later gates. A structurally valid `.qs` can still have unresolved objective semantics; an embedding found on an idealized target need not work on a real QPU; failure of a heuristic to find an embedding does not prove mathematical non-embeddability.

## 3. Dataset results — verified from `QOBLib_instances_info.csv`

| Problem family | Files | Variables: min–max | Median variables | Median interactions | Median graph density |
|---|---:|---:|---:|---:|---:|
| Market Split | 156 | 20–140 | 80 | 3,160 | 100.00% |
| LABS | 99 | 3–5,050 | 1,326 | 81,600 | 9.29% |
| Portfolio | 128 | 710–4,665 | 2,087.5 | 148,402.5 | 6.68% |
| Independent Set | 50 | 17–4,000 | 193 | 5,316.5 | 21.39% |

**Data checks:** 433/433 `structural_validation=passed`; 433/433 offsets recorded as explicit; 433/433 stored optimization direction remains `unknown`, and coefficient convention remains `unverified` in the current CSV. Do not report these as semantically validated. The header's `Non-zeros` counts stored coefficient entries, **not graph edges**. Edges are nonzero off-diagonal pairs; diagonal entries are unary biases. In 66 instances (2 LABS, 64 Portfolio), at least one declared variable has no stored diagonal coefficient. This is mathematically permissible and is not by itself a parser error.

**Reproducible working artifacts:**
- QOBLib source repository at commit `2b400f43` (recorded baseline)
- `my_code/extract_qubos.py` — source-preserving extraction utility
- `extracted_qb/<family>/.../<instance>.qs` — extracted data
- `my_code/qubo_reader/` — `.qs` parser and inventory module
- `extracted_qb/_reports/QOBLib_instances_info.csv` — one row per QUBO instance
- `QOBLib_Family_Summary_2026-10-22.csv` — compact four-family rollup (prepared from the attached CSV)

## 4. Scientifically relevant observations and decisions

1. **Separate existence, structure and semantics.** Header variable count is distinct from the number of diagonal coefficients; the latter need not equal the former. Preserve all declared variables, even those without diagonal entries or interactions.
2. **Do not infer energy conventions from appearance alone.** Zimpl `.qs` serialization, symmetric matrix entries and a solver's polynomial/BQM coefficients may differ by a factor of two on off-diagonal terms. Preserve raw terms and record the evidence behind any transformation.
3. **Do not conflate objective directions.** Independent Set's source comment says `maximize`, while inspected numerical coefficients agree with the sign-negated minimization landscape. This is a specific finding requiring explicit validation; do not automatically extrapolate to other families.
4. **Comments are not reliable instance metadata by themselves.** For example, `labs006.qs` contains a model-default `# param n := 47`, whereas the instance header declares 21 QUBO variables (consistent with LABS sequence length 6). Prefer the parsed numerical contract and verify against generation logic.
5. **Quantify uncertainty rather than hiding it.** `unknown` and `unverified` are legitimate results, not missing-data failures. Semantic uncertainty may not prevent extracting a logical graph, but it can prevent defensible energy comparisons.
6. **Decouple stages.** The extractor only handles archives. Reader functions parse raw files; interpretation applies documented conventions; graph builders, embedders and solver interfaces come later. This keeps Q_Opt integration incremental.
7. **No binary conclusion from an unsuccessful heuristic.** Record attempts, parameter presets, budgets and target-graph identity. Store the actual mapping for every accepted embedding, not just a quality score.

## 5. Next working actions

1. Manually cross-check representative raw `.qs` files against their parsed CSV rows, especially the Portfolio example with 1,065 variables, 1,050 diagonal coefficients and 37,635 interactions.
2. Audit the full inventory for consistency and anomalies; refine validation statuses where necessary.
3. Build/verify the canonical logical interaction graphs, retaining all declared variables.
4. Establish family-specific semantic interpretations *where supported by evidence*, documenting unknowns.
5. Begin multi-topology Minorminer experiments with configurable targets/presets/repetitions; characterize embedding success, cost and reproducibility.

## 6. Open scientific questions

- Which `.qs` coefficient conventions are authoritative **for each family**, and which require further verification?
- Can objective sign/direction and energy offsets be related reliably to the original optimization problem? Where must we record an unknown relation?
- What embedding-attempt budgets, target graph defects, metrics and acceptance thresholds yield useful rather than misleading classifications?
- What is the right representation for saved source graphs, target graphs, embedding mappings and later QPU-versus-classical run identities?
- How will idealized-target results transfer to the available processors' actual working graphs in November?

**Bottom line:** The raw data are fully extracted and structurally parsable, and we now have a dataset-wide inventory. The scientifically consequential gates—convention-aware interpretation, graph validity, embedding evidence and eventual QPU confirmation—remain ahead.
