# LABS006 — How we validated our QUBO Reader (so far)

**Status: Phase B, paused after the dimod adapter test.**  
This is a short record of tests we actually ran, not a claim that end-to-end validation is finished.

## The simple idea

We had **two separate questions**:

1. **Source interpretation:** What do the coefficients in `labs006.qs` mean? We must not guess.
2. **Pipeline consistency:** Once we choose that meaning, does our Reader preserve the energies through conversion and adapters?

**The Opus lesson that motivated the stronger check:** *A wrong QUBO convention can still produce the correct optimum.* So we compared energies for many assignments, not just the best energy.

**Setup:** Run all Python snippets from the **QOBLIB repository root**, using the environment where `numpy`, `dimod`, and the Reader are installed. We use `labs006.qs` (21 binary variables, offset 55). The working hypothesis is that variables 1–6 are LABS variables `x`, and the other 15 are auxiliary variables `z`.

---

## Part A — Establish what `labs006.qs` means

### 1. Read the original problem and QUBO model

**Why:** We need an independent description of LABS before interpreting the stored numbers.  
**What we found:** LABS is a minimization problem. Its original energy is defined on spins ±1. QOBLib provides a QUBO model with auxiliary variables and penalty `P = 10000`, plus a LABS checker and a known optimum for `labs006` of **7**. The `.qs` header declares offset **55**.

```bash
cat 02-labs/README.md
cat 02-labs/models/quadratic_unconstrained/README.md
cat 02-labs/check/README.md
cat 02-labs/solutions/README.md
head -n 20 extracted_qb/labs/labs006/labs006.qs
grep -E '^(1 1|2 2|1 2) ' extracted_qb/labs/labs006/labs006.qs
```

**Important source detail:** The model README has an apparent `x[i+1]` versus `x[i+k]` discrepancy in the penalty expression. Our direct model calculations used the `x[i+k]` expression printed in the `.qs` header. This should be resolved against the authoritative generator later; it does not change the recorded test outputs.

### 2. One easy assignment: `x=110000`, all auxiliaries `z=0`

**Why:** Compare the published mathematical QUBO formula with the Reader under both conventions on a case that activates an interaction.  
**Result:** Direct model = **10007**; Reader symmetric = **10007**; Reader upper triangular = **4987**. The symmetric interpretation matched.

**Direct calculation from the model:**

```python
n = 6
x = [1, 1, 0, 0, 0, 0]

energy = sum(
    sum(1 - 2*x[i] - 2*x[i+k]
        for i in range(n-k))**2
    for k in range(1, n)
)

penalty = 10000 * sum(
    x[i] * x[i+k]
    for k in range(1, n)
    for i in range(n-k)
)

print("Model energy:", energy + penalty)
```

**Same assignment through our Reader:**

```python
from my_code.qubo_reader.model import load_qs
from my_code.qubo_reader.conventions import interpret_qubo, evaluate_interpreted

raw = load_qs("extracted_qb/labs/labs006/labs006.qs")
bits = [1, 1] + [0] * 19

for convention in ("symmetric", "upper_triangular"):
    interpreted = interpret_qubo(
        raw,
        source_convention=convention,
        source_direction="minimize",
    )
    print(convention, evaluate_interpreted(interpreted, bits))
```

### 3. More assignments: hold auxiliaries fixed

**Why:** One matching example is weak evidence. We tested all 64 `x` assignments with auxiliaries first all **0**, then all **1**, including interactions involving auxiliaries.  
**Results:**

| Auxiliary setting | Symmetric | Upper triangular |
|---|---:|---:|
| All `z=0` | **64/64** | 7/64 |
| All `z=1` | **64/64** | 0/64 |

**All 64 assignments with `z=0`:**

```python
from my_code.qubo_reader.model import load_qs
from my_code.qubo_reader.conventions import interpret_qubo, evaluate_interpreted

raw = load_qs("extracted_qb/labs/labs006/labs006.qs")

for convention in ("symmetric", "upper_triangular"):
    q = interpret_qubo(raw, source_convention=convention, source_direction="minimize")
    matches = 0

    for mask in range(64):
        x = [(mask >> i) & 1 for i in range(6)]
        bits = x + [0] * 15

        model_energy = sum(
            sum(1 - 2*x[i] - 2*x[i+k] for i in range(6-k))**2
            for k in range(1, 6)
        ) + 10000 * sum(
            x[i]*x[i+k] for k in range(1, 6) for i in range(6-k)
        )

        matches += evaluate_interpreted(q, bits) == model_energy

    print(f"{convention}: {matches}/64 matches")
```

**Single check with `x=000000`, `z=111...`:** direct model **451375**, symmetric **451375**, upper triangular **451055**.

```python
from my_code.qubo_reader.model import load_qs
from my_code.qubo_reader.conventions import interpret_qubo, evaluate_interpreted

raw = load_qs("extracted_qb/labs/labs006/labs006.qs")
bits = [0] * 6 + [1] * 15

print("Model expected:", 25 * sum(i*i for i in range(1, 6)) + 10000 * 3 * 15)

for convention in ("symmetric", "upper_triangular"):
    q = interpret_qubo(raw, source_convention=convention, source_direction="minimize")
    print(convention, evaluate_interpreted(q, bits))
```

**All 64 assignments with `z=1`:**

```python
from my_code.qubo_reader.model import load_qs
from my_code.qubo_reader.conventions import interpret_qubo, evaluate_interpreted

raw = load_qs("extracted_qb/labs/labs006/labs006.qs")

for convention in ("symmetric", "upper_triangular"):
    q = interpret_qubo(raw, source_convention=convention, source_direction="minimize")
    matches = 0

    for mask in range(64):
        x = [(mask >> i) & 1 for i in range(6)]
        bits = x + [1] * 15

        model_energy = sum(
            sum(5 - 2*x[i] - 2*x[i+k] for i in range(6-k))**2
            for k in range(1, 6)
        ) + 10000 * sum(
            3 - 2*x[i] - 2*x[i+k] + x[i]*x[i+k]
            for k in range(1, 6) for i in range(6-k)
        )

        matches += evaluate_interpreted(q, bits) == model_energy

    print(f"{convention}: {matches}/64 matches")
```

### 4. Independently calculate the best possible LABS energy

**Why:** We need a reference that does not use our Reader or QUBO coefficients.  
**Result:** The original six-spin LABS formula has minimum energy **7**, attained by **28** sequences. This agrees with QOBLib's published optimum.

```python
from itertools import product

energies = []
for spins in product((-1, 1), repeat=6):
    energy = sum(
        sum(spins[i] * spins[i+k] for i in range(6-k))**2
        for k in range(1, 6)
    )
    energies.append(energy)

print("Minimum LABS energy:", min(energies))
print("Number of optimal sequences:", energies.count(min(energies)))
```

### 5. Full projection test: use *all* 21-bit assignments

**Why:** Keeping auxiliaries fixed is not enough to test the reduction. For each of the 64 original LABS sequences, find the **smallest QUBO energy over every possible choice of 15 auxiliaries** and compare it with the original LABS energy.

**What ran:** All **2,097,152** possible 21-bit assignments, processed in NumPy batches.  
**Result:** Symmetric **64/64** matches; upper triangular **7/64** matches. **Both** conventions gave optimum **7** — exactly why optimum alone is not enough.

```python
import numpy as np
from my_code.qubo_reader.model import load_qs

q = load_qs("extracted_qb/labs/labs006/labs006.qs")
assert q.num_variables == 21
assert q.offset is not None
assert all(t.coefficient == int(t.coefficient) for t in q.raw_terms)

best = {
    "symmetric": np.full(64, np.iinfo(np.int64).max),
    "upper_triangular": np.full(64, np.iinfo(np.int64).max),
}

for start in range(0, 1 << 21, 1 << 16):
    masks = np.arange(start, start + (1 << 16), dtype=np.int64)
    diagonal = np.full(len(masks), int(q.offset), dtype=np.int64)
    interactions = np.zeros(len(masks), dtype=np.int64)

    for term in q.raw_terms:
        active = ((masks >> (term.i - 1)) & 1) & ((masks >> (term.j - 1)) & 1)
        if term.i == term.j:
            diagonal += int(term.coefficient) * active
        else:
            interactions += int(term.coefficient) * active

    sequence_ids = masks & 63
    np.minimum.at(best["symmetric"], sequence_ids, diagonal + 2 * interactions)
    np.minimum.at(best["upper_triangular"], sequence_ids, diagonal + interactions)

reference = []
for mask in range(64):
    spins = [1 - 2 * ((mask >> i) & 1) for i in range(6)]
    reference.append(sum(
        sum(spins[i] * spins[i+k] for i in range(6-k))**2
        for k in range(1, 6)
    ))

for convention, energies in best.items():
    print(f"{convention}: {np.count_nonzero(energies == reference)}/64 matches")
    print(f"  Minimum: {energies.min()}")
```

**What this establishes:** Strong evidence that `symmetric/minimize` is the correct interpretation for **this file**, assuming the first six bits are the original LABS variables and the model has the expected energy relation. It does not establish conventions for every QOBLib family.

---

## Part B — Check our conversion pipeline

### 6. Convert the now-interpreted QUBO to target conventions

**Why:** After choosing the source meaning, changing representation must preserve the mathematical energy (or negate it if we deliberately reverse min/max).

**Result for `110000...`:** interpreted **10007**; upper-triangular/minimize **10007**; symmetric/maximize **−10007**.

```python
from my_code.qubo_reader.model import load_qs
from my_code.qubo_reader.conventions import (
    interpret_qubo, convert_qubo, evaluate_interpreted
)
from my_code.qubo_reader.adapters import to_objective_function

raw = load_qs("extracted_qb/labs/labs006/labs006.qs")
source = interpret_qubo(
    raw,
    source_convention="symmetric",
    source_direction="minimize"
)

bits = [1, 1] + [0] * 19
print("Interpreted:", evaluate_interpreted(source, bits))

for convention, direction in [
    ("upper_triangular", "minimize"),
    ("symmetric", "maximize"),
]:
    converted = convert_qubo(
        source,
        target_convention=convention,
        target_direction=direction
    )
    print(convention, direction, to_objective_function(converted)(bits))
```

**Limit:** This run checks one assignment, not all possible assignments.

### 7. Check the real dimod BQM object

**Why:** Our adapter must produce a BQM that an external library evaluates in the same way as our interpreted QUBO.  
**Result:** **128/128** checked assignments matched; **21** variables; offset **55.0**.

```python
from my_code.qubo_reader.model import load_qs
from my_code.qubo_reader.conventions import (
    interpret_qubo, convert_qubo, evaluate_interpreted
)
from my_code.qubo_reader.adapters import to_dimod_bqm

raw = load_qs("extracted_qb/labs/labs006/labs006.qs")
source = interpret_qubo(
    raw, source_convention="symmetric", source_direction="minimize"
)
converted = convert_qubo(
    source, target_convention="upper_triangular", target_direction="minimize"
)
bqm = to_dimod_bqm(converted)

matches = 0
for auxiliary_value in (0, 1):
    for mask in range(64):
        bits = [(mask >> i) & 1 for i in range(6)] + [auxiliary_value] * 15
        sample = {i + 1: bit for i, bit in enumerate(bits)}

        expected = float(evaluate_interpreted(source, bits))
        actual = bqm.energy(sample)
        assert abs(expected - actual) < 1e-8
        matches += 1

print(f"dimod energy matches: {matches}/128")
print(f"BQM variables: {len(bqm.variables)}")
print(f"BQM offset: {bqm.offset}")
```

**Limit:** We checked BQM energies; we did not run a sampler or a solver here.

---

## STOP — where we are now

We have validated the **LABS006 source interpretation** and checked the **conversion + dimod adapter** on specified assignments. **We have not completed end-to-end validation.**

**Next practical step:** Check the remaining local outputs (`to_objective_function` across multiple assignments and NetworkX graph structure), then examine the MQLib file adapter and run a **real MQLib executable** to identify its input semantics. Before reporting solver results, implement and check energy restoration against the returned assignment.

We first established how to read one real QOBLib QUBO by comparing it with the original LABS model, then tested whether our conversion and dimod outputs preserve those energies. MQLib execution and result restoration are still ahead.
