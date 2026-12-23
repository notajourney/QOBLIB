# Review: QOBLib QUBO Reader — design feedback and validation plan

**Reviewed:** `my_code/qubo_reader/README.md`, development snapshot of 2026-11-16
**Basis:** the README only; the source code was not reviewed
**Date:** 2026-11-18
**Companion:** `qubo_semantics_probe.py`, an independent tester (see §11)

---

## Summary

The architecture is right. It keeps three objects apart: the stored numbers (`QuboInstance`), the interpreted polynomial (`InterpretedQubo`) and the converted target (`ConvertedQubo`). That is the discipline the planned GECCO 2027 paper argues for: the QUBO encoding is an experimental variable and must be stated, not assumed. The README is also unusually honest about what its tests show and what they don't.

The weak points are elsewhere:

- only two conventions can be expressed;
- the README asks for "documented justification" of source assumptions but never says what would count;
- the MQLib convention is still assumed;
- the reference path won't scale to large instances or run fast enough inside an evolutionary loop.

Building the companion tester also turned up a methodological point (§3.3): **matching a published optimum value does not settle the convention.**

| # | Recommendation | Priority | Phase |
|---|---|---|---|
| 1 | Describe a convention as (diagonal factor, off-diagonal factor) and add ½·xᵀQx | High | A |
| 2 | Settle source semantics per family with exhaustive projection tests against an outside reference, not optimum values alone | High | B |
| 3 | Settle MQLib semantics with a 3-line probe file (the documented example can't do it) | High | B |
| 4 | Re-evaluate every returned assignment and restore energies through one function | High | B |
| 5 | Add a fast float/int64 evaluator, checked against the Decimal reference | Medium | B |
| 6 | Enforce Decimal exactness (trap `Inexact`); count float-lossy coefficients | Medium | A |
| 7 | Let adapters own the matrix convention; freeze the derived objects; hash source files | Medium | A |
| 8 | Do the QUBO→Max-Cut encoding before bulk loading (the paper needs it) | Medium | B/C |
| 9 | Make README examples executable; run tests in CI; split README from the semantics contract | Low | A |

---

## 1. What the design gets right

- **Nothing is guessed.** Direction and coefficient convention are explicit caller decisions, and source comments are kept as provenance rather than treated as authority.
- **Raw data is preserved.** Interpretation and conversion produce new objects; the stored numbers are never changed in place.
- **A missing offset is not zero.** The three states (absent, zero, overridden) are kept distinct.
- **Adapters are organized by output data type, not by solver.** New consumers need a new adapter only when the data structure differs.
- **The temporary-file lifecycle is explicit.** The multiprocessing hazard (leaving the `with` block before an asynchronous job finishes) is correctly identified.

## 2. Two conventions aren't enough

Both named conventions store the upper half. What differs is how many times an off-diagonal entry counts. The name `upper_triangular` describes the storage, not the meaning, and that invites confusion.

A third convention is common in QP tooling: **½·xᵀQx**. CPLEX's LP format, for example, writes quadratic objective terms in square brackets followed by "/2", with each off-diagonal pair given once. Under this convention off-diagonals count once, but **diagonal entries count half**. That breaks the README's §2 statement that diagonal entries always count once. QOBLib QUBOs come out of MIP/QP modelling pipelines, so this convention is a realistic possibility, not an academic one.

**Recommendation.** Describe a convention as a pair of factors. A stored diagonal entry contributes *d·q·xᵢ*; a stored off-diagonal entry contributes *o·q·xᵢxⱼ*:

| Convention | (d, o) | Running toy file (`7`, `1 1 -2`, `1 2 3`) |
|---|---|---|
| polynomial (README: `upper_triangular`) | (1, 1) | E = 7 − 2x₁ + 3x₁x₂ |
| symmetric xᵀQx | (1, 2) | E = 7 − 2x₁ + 6x₁x₂ |
| half-symmetric ½·xᵀQx | (½, 1) | E = 7 − x₁ + 3x₁x₂ |

Interpretation and conversion then become a rescaling by these factors, plus the direction sign. Adding a convention later only adds a row.

## 3. Evidence for source assumptions

### 3.1 What QOBLib documents

QOBLib's top-level README does not describe the `.qs` format: nothing on triangle storage, the off-diagonal factor, direction or offset. It defers format details to per-problem READMEs, which I did not check. The repository does have two kinds of outside reference that the reader can use:

- `solutions/`: optimal or best-known solutions with their objective values;
- `check/`: per-class programs that verify solution correctness and feasibility.

If a `check/` program evaluates QUBO solutions, that program *defines* the convention operationally, and it is the strongest evidence available.

### 3.2 The projection test

For LABS there is an even better reference: the energy function itself, E_LABS(s) = Σₖ Cₖ(s)². A correct quadratization with an adequate penalty satisfies, for **every** sequence x,

> min over auxiliaries y of Q(x, y) = E_LABS(x).

A single exhaustive enumeration of all 2ⁿ assignments gives the left-hand side for all 2ᴺ sequences at once, under every hypothesis. For labs006 (n = 21) this takes about a second. The test compares 64 values, not one, so it is far harder for a wrong hypothesis to pass by accident.

### 3.3 Lesson from building the tester: the optimum value is not decisive

In chat I suggested checking that the right reading reproduces the published optimum, decodes to a sequence with that energy, and satisfies yᵢⱼ = xᵢxⱼ. **The self-test shows this was too optimistic.**

I built a synthetic LABS N=6 QUBO (all-pairs Rosenberg quadratization, n = 21), stored it in the symmetric convention, and enumerated it under each hypothesis:

| Hypothesis | Optimum | # optimal | Projection equal / below / above | Verdict |
|---|---:|---:|---:|---|
| polynomial / minimize (**wrong**) | **7** | 4 | 7 / 0 / 57 | INCONSISTENT |
| symmetric / minimize (true) | 7 | 28 | 64 / 0 / 0 | EXACT |
| half-symmetric / minimize | 31 | 28 | 4 / 0 / 60 | AFFINE (α = 0.5, β = 27.5) |
| all three under maximize | — | — | 0 / 64 / 0 | INCONSISTENT |

The wrong reading reaches E* = 7 exactly. Several optimal LABS sequences differ from a constant sequence in a single spin. With one xᵢ = 1 and every auxiliary 0, no off-diagonal term is active, so the off-diagonal factor doesn't matter. Those assignments decode correctly and satisfy the auxiliary relations too, so **all three proposed checks pass under the wrong convention.** Only two things expose it:

- the projection test over all 64 sequences;
- the number of optimal assignments: 4 instead of the 28 optimal sequences, since each sequence has a unique auxiliary completion.

The toy file shows the same effect: its minimum, 5 at x = (1, 0, 0, 0), is the same under the polynomial and symmetric readings.

**Rule:** treat an optimum value as necessary evidence, never sufficient. Use tests that exercise many assignments with active interactions.

### 3.4 Hints about labs006 (to confirm)

- n = 21 = 6 + C(6, 2), which fits N = 6 sequence variables plus 15 pair auxiliaries.
- The stored offset 55 equals E_LABS of a constant sequence for N = 6: Σₖ (6 − k)² = 25 + 16 + 9 + 4 + 1 = 55. That is exactly the constant term of E_LABS written in binary variables. It suggests the QUBO value *is* the LABS energy, with no rescaling. It doesn't separate the conventions, though, because x = 0 activates no term.
- The synthetic all-pairs quadratization has 70 off-diagonal entries; the README reports 117 interactions for labs006. QOBLib therefore quadratizes differently (different pairing or penalty form). The projection test doesn't depend on that structure, but it does assume the sequence variables are 1..6 in order. If no hypothesis passes, check that first (`--seq-vars`).
- For N = 6: E* = 7, reached by 28 of the 64 sequences (verified independently by plain enumeration).

### 3.5 A per-family assumption registry

Phase C's "one explicit fixed source interpretation for a collection" should be a versioned data file (YAML/TOML), not call-site arguments. One record per family:

```yaml
# Illustrative only: fill every field from the actual probe run.
labs:
  convention: [d, o]          # (diagonal factor, off-diagonal factor)
  direction: minimize|maximize
  offset: from_file
  evidence: >
    qubo_semantics_probe brute labs006.qs --labs auto: <hypothesis> EXACT
    (64/64 sequences), all other hypotheses inconsistent; file sha256 <...>
  established_by: <name>
  date: <YYYY-MM-DD>
```

This registry is also a concrete artifact for the paper: the hidden variable made explicit, with its evidence attached.

## 4. MQLib's input semantics

### 4.1 What the guide says, and what it leaves open

MQLib's usage guide (`bin/README.md`) specifies:

- an `n m` header (m = number of data lines);
- 1-based records `a b w`, each meaning Qₐᵦ = w;
- only one half listed (if `a b w` is present, `b a w` must not be);
- `#` comments.

It does **not** say whether Q is symmetric or whether xᵀQx is maximized or minimized. The command-line output reports the best objective as the fourth comma-separated field, `-ps` prints the best solution, and a check that each new best objective matches its variable values runs by default (`-nv` turns it off).

### 4.2 The documented example can't settle the factor

The guide's sample (`bin/sampleQUBO.txt`) is Q = [5 −6 0; −6 3 −1; 0 −1 1], and BURER2002 reports a best objective of 6. Under each hypothesis:

| Hypothesis | max | min |
|---|---:|---:|
| polynomial | 6 | 0 |
| symmetric | 6 | −5 |
| half-symmetric | 3 | −2.5 |

A reported 6 establishes **maximization** and rules out ½·xᵀQx. It **cannot distinguish counting off-diagonals once from counting them twice.** MQLib's built-in objective check is no help here, because it only compares MQLib with its own reading of the file.

### 4.3 A file that settles it

```text
3 3
1 1 -1
2 2 -1
1 2 3
```

| Hypothesis | max | min |
|---|---:|---:|
| polynomial | 1 | −1 |
| symmetric | **4** | −1 |
| half-symmetric | 2 | −0.5 |

A reported best of 4 confirms the reader's `to_mqlib_file` assumption (symmetric, maximize); 1 or 2 contradicts it. Variable 3 appears in no record, which also checks that MQLib accepts isolated variables.

### 4.4 Plumbing check with the README's own toy output

The README's MQLib file (`4 2`, `1 1 2`, `1 2 -1.5`) exercises a decimal coefficient, two isolated variables and the offset-restore arithmetic. Under symmetric/maximize the best is 2 at x = (1, 0, 0, 0). Restoring the interpreted energy:

> E_interp = s · (reported + converted.offset) = −1 · (2 + (−7)) = 5,

which equals the minimum of the interpreted polynomial 7 − 2x₁ + 3x₁x₂. This case doesn't separate the factors (both give 2); it tests the pipeline.

### 4.5 A note on internal conversion

The guide's example runs BURER2002 on a QUBO file. To my understanding that is a Max-Cut heuristic, which would mean MQLib converts between QUBO and Max-Cut internally. For the hyper-heuristic arm of the paper, that is one more transformation outside your control, and another reason for §5.

## 5. Check semantics on every run, not once in Phase B

1. **One restore function** in `conventions.py`, e.g. `restore_interpreted_energy(converted, reported_without_offset)`, returning s · (reported + converted.offset). Experiment scripts should never redo this arithmetic by hand. This is also where the Q_Opt `MQLibInterface` double-conversion risk would surface.
2. **Never trust a solver's reported energy.** Parse the returned assignment (`-ps` for MQLib; samples from dwave-samplers/SQA), re-evaluate it with the exact interpreted objective, and assert agreement with the restored value. Every run then doubles as a semantic test. Any mismatch is a bug in either the convention, the offset or the direction, and it is caught immediately.
3. **Log the full assumption tuple with each result:** file hash, family, convention pair, direction, offset source, adapter, solver version.

## 6. Scale, speed and exactness

- **Use inside an ES loop.** `to_objective_function` evaluates Decimals in pure Python per call and accepts only native-int sequences, so numpy arrays are rejected. That is fine as a reference oracle, but too slow for an evolution strategy evaluating millions of candidates. dimod's `bqm.energies(samples)` already gives a vectorized batch evaluator through the existing adapter, or add a `scipy.sparse`/numpy one. Check either against the Decimal path on random assignments, including the 1-based → 0-based index shift.
- **Instance size.** QOBLib ranges from about 20 to more than 3,000,000 variables, so dictionaries of Decimals will not hold the largest instances in memory. QOBLib favours integer coefficients, so int64 arrays are exact for most families (watch overflow on penalty-heavy encodings). Keep Decimal for non-integer families.
- **"Exact" Decimal is exact only to the context precision** (28 significant digits by default). Enforce it instead of assuming it:

  ```python
  from decimal import localcontext, Inexact
  with localcontext() as ctx:
      ctx.traps[Inexact] = True    # any rounding now raises decimal.Inexact
      converted = convert_qubo(interpreted, ...)
  ```

- **Float crossing in `to_dimod_bqm`.** Instead of a general caveat, count the lossy coefficients, `sum(Decimal(float(c)) != c for c in coeffs)`, and record the count with the result (warn above zero).

## 7. Smaller design points

- **Let adapters own the matrix convention.** A dimod BQM is already convention-free: its quadratic bias is the full coefficient of xᵢxⱼ. MQLib's convention is a property of its file format. Asking the caller for a target convention that has exactly one legal value per adapter is ceremony. Direction is the caller's real choice; each adapter can convert internally to its own format's convention. Then `to_mqlib_file` is the single place that knows "MQLib = symmetric, maximize".
- **The converted NetworkX graph should carry bᵢⱼ**, the full polynomial coefficient, and not the symmetric half-entry. A graph consumer has no way to know about the factor of 2.
- **Freeze `InterpretedQubo` and `ConvertedQubo`** (frozen dataclasses, `types.MappingProxyType` for the dictionaries). They hold references back to the raw instance, and that chain of references is the point of the design; leaving it mutable "by convention" undercuts it.
- **Identity by content.** Add the SHA-256 of the `.qs` file to provenance. QOBLib is a living repository, so a path does not identify content. The tester already prints it.
- **Two NetworkX functions.** Rename them so they cannot be confused (e.g. `raw_support_graph` vs `converted_qubo_graph`) and stamp `G.graph["coefficient_semantics"]`.
- **Test hygiene.** `test_legacy_inventory_still_works` imports `inventory.py`, which is outside the module. Move it to an integration-test file so the unit suite only depends on the reader.

## 8. Roadmap

- **QUBO→Max-Cut encoding before bulk loading.** The paper's experimental arm uses Max-Cut with MQLib's hyper-heuristic, so this encoding is needed on the GECCO 2027 timeline, earlier than Phase C. It fits the reader's discipline as a separate module with an exact, recorded affine relation:
  1. Write E(x) as an Ising energy c′ + Σ hᵢsᵢ + Σ Jᵢⱼsᵢsⱼ.
  2. Add a node 0 with weights w₀ᵢ = hᵢ, set wᵢⱼ = Jᵢⱼ, and fix s₀ = +1.
  3. Because sᵤsᵥ = 1 − 2·[u, v separated], E = c′ + W − 2·cut(S), where W = Σ w.
  4. Test it exhaustively, the same way as the conventions.
- **A ready-made figure for the paper.** The README's "same file, two energies" example could illustrate the paper's first part: the same file gives different landscapes and possibly different optima. Showing that the optimal *assignments* differ, not just the values, would be the strongest version.

## 9. Documentation and test status

- **What has actually run.** Only the 13 adapter tests have run on the real code. The "7 OK" and "6 OK" results come from a reconstruction built from source text, not from the repository, so treat them as unverified until the full suite runs (Phase A already lists this).
- **Make §8 executable.** Turn the README's §8 example into a test (or doctest) so the documentation can't drift from the code.
- **Split the documentation.** A 645-line README will drift. Keep a short README (purpose, install, quick start, status) and a stable `SEMANTICS.md` holding the mathematical contract. Replace prose test status with a CI run.

## 10. Action checklist

**Phase A (additions)**
- [ ] Replace the two-value convention enum with (diagonal factor, off-diagonal factor); add half-symmetric; rename `upper_triangular`.
- [ ] Trap `Inexact` in the conversion layer; count float-lossy coefficients in the BQM adapter.
- [ ] Freeze the derived objects; add the source SHA-256 to provenance.
- [ ] Make the README §8 example a test; move the inventory test out of the unit suite.

**Phase B (additions)**
- [ ] `python3 qubo_semantics_probe.py selftest` → all pass.
- [ ] `brute labs006.qs --labs auto --compare-reader`: exactly one hypothesis EXACT; the reader agrees with the probe.
- [ ] For each family's smallest instance: projection test where a reference energy exists; otherwise `check/` and `solutions/`, preferring tests with many active interactions. Record each result in the assumption registry.
- [ ] `mqlib --mqlib-bin …`: the final consistent set must be `symmetric/maximize`; the offset restore of the toy must give 5.
- [ ] Implement the restore function and per-run re-evaluation of returned assignments.
- [ ] Fast evaluator, checked against the Decimal reference.

**Before Phase C**
- [ ] QUBO→Max-Cut encoding module with exhaustive affine-relation tests.

## 11. Companion tester: `qubo_semantics_probe.py`

A single-file script, independent of `my_code.qubo_reader` (its own parser and evaluator), so it serves as a second implementation. It needs Python 3.9+ and numpy.

| Command | What it does |
|---|---|
| `selftest` | Builds synthetic LABS N=6 files stored in each of the three conventions and checks that the projection test identifies the stored convention uniquely and that the optimum is 7. Runs a mock MQLib with off-diagonal factor 2 and then 1, and checks that the probe identifies each. |
| `brute FILE.qs [--labs N\|auto] [--seq-vars 1-6] [--expected-optimum V] [--offset V] [--compare-reader --repo-root .] [--json out.json]` | Prints the file's SHA-256, counts, offset source and warnings. Enumerates all 2ⁿ assignments under the six hypotheses (three conventions × two directions), reporting each optimum (exact), the number of optimal assignments and examples. With `--labs`, runs the projection test. With `--compare-reader`, checks the reader's counts and offset, and compares `evaluate_interpreted` against the probe on 202 assignments for both reader conventions. |
| `mqlib --out-dir DIR [--mqlib-bin PATH] [--heuristic BURER2002] [--runtime 1]` | Writes the three probe files of §4 plus `EXPECTED.txt`. With a binary, runs each file, parses the objective and the `-ps` solution, marks which hypotheses are consistent with both, intersects the results across files, and runs the offset-restore check. |

**Typical session (from the QOBLIB root):**

```bash
python3 qubo_semantics_probe.py selftest
python3 qubo_semantics_probe.py brute extracted_qb/labs/labs006/labs006.qs \
        --labs auto --compare-reader --repo-root . --json labs006_probe.json
python3 qubo_semantics_probe.py mqlib --out-dir mqlib_probe --mqlib-bin /path/to/MQLib
```

**Reading the output.**

- *Projection verdicts:*
  - **EXACT**: min over auxiliaries equals E_LABS for every sequence.
  - **OPTIMUM-PRESERVING**: weaker; the penalty is too weak for some non-optimal sequences, but the optimum and the optimal set agree.
  - **AFFINE**: equal up to α·E + β; look at the offset or a scaling.
  - **INCONSISTENT**.
- *Decisiveness warnings:* the script flags when the optimum value alone would have accepted more than one hypothesis.
- *Exit codes:* 0 on success; 1 when the reader cross-check or the MQLib check contradicts the reader's assumptions; 2 for unusable input.

**Runtime.** n = 21 takes about 1 s and n = 24 about 6 s; enumeration is refused above n = 26 unless `--max-vars` is raised.

**Assumptions to check on first use.**

- Offsets are read from comments matching "offset" (e.g. `# ObjectiveOffset 55`); override with `--offset`.
- LABS sequence variables default to 1..N.
- The MQLib output parser expects the objective in the fourth CSV field of the first result line, as documented, and takes the solution from the first following line holding n values of 0/1. If MQLib prints the solution differently, the script reports "NOT FOUND" and shows the raw output, so adjust `parse_mqlib_output`.

**Self-test result (2026-11-18):** all 15 checks passed (Python 3.13, numpy 2.5).

---

## Sources

- QOBLIB repository (README; `solutions/`, `check/`, `misc/` descriptions): https://github.com/ZIB-AOPT/QOBLIB
- QOBLIB paper: Koch et al., *Quantum Optimization Benchmarking Library — The Intractable Decathlon*, arXiv:2504.03832, https://arxiv.org/abs/2504.03832
- QOBLIB scale and baselines (news summary): https://quantumcomputingreport.com/?p=45183
- QOBLIB problem-class overview (LABS listed as minimization): https://bernalde.github.io/QOBLIB/
- MQLib usage guide (input formats, CLI output, `-ps`, `-nv`, sample QUBO): https://github.com/MQLib/MQLib/blob/master/bin/README.md
- MQLib repository and citation (Dunning, Gupta, Silberholz, INFORMS J. Computing 30(3), 2018): https://github.com/MQLib/MQLib
- CPLEX LP file format, quadratic terms ([ … ] / 2 convention): https://www.ibm.com/docs/en/SSSA5P_22.1.1/ilog.odms.cplex.help/CPLEX/FileFormats/topics/LP_Quadratic.html
