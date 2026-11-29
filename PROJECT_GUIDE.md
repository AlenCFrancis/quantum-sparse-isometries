# PROJECT GUIDE: Sparse State Preparation + Householder Reflections

Step-by-step instructions for implementing **Sections 2 and 3** of
**Malvetti, Iten & Colbeck, "Quantum Circuits for Sparse Isometries" (Quantum, 2021)**.
The paper is at `paper/malvetti2021.pdf` and is the source of truth.

This file is meant for both the human (a beginner in quantum computing who must be able
to explain every line) and the coding agent. Follow the stages in order. **Stop at every
checkpoint and wait for approval.**

---

## PART 1: What are we doing, and why?

**Goal.** Build a quantum circuit, using only CNOT and single-qubit gates, that prepares a
*sparse* n-qubit state |v> (a state with few non-zero amplitudes) from |0...0>, using far
fewer CNOTs than a generic (dense) method. Then use it to build Householder reflections.

**Why CNOTs?** CNOTs are the expensive gates on real hardware, so the paper's cost metric
is the CNOT count.

**The trick (Section 2), in plain words.**
1. Work backwards: build a circuit that maps |v> to a simple state, then invert it.
2. Let `nnz` = number of non-zero amplitudes and `s = ceil(log2(nnz))`.
3. Split the n qubits into a **block register** (n - s qubits) and a **row register**
   (s qubits). Every basis state is |block>|row>.
4. **Pivoting** (Algorithm 1) uses CNOT and multi-controlled-NOT gates, which just
   *permute basis states*, to move all non-zero entries into one **target block** `t`.
   Afterwards the state is `|t> (x) |v~>` where |v~> is a dense s-qubit state.
5. Prepare |v~> on the s row qubits with ordinary dense state preparation, then undo the
   pivot gates in reverse order. Result: |v>.

**Section 3.** A Householder reflection is `H_v = I - 2|v><v|`. The paper builds it as
`H_v = SP_v . H_0 . SP_v^dagger`, where `SP_v` is state preparation and
`H_0 = I - 2|0..0><0..0|` is a simple multi-controlled gate. Using sparse `SP_v` makes
`H_v` cheap for sparse `v`. Eq. (2) gives a reflection mapping |v> to a phase times |w>.

---

## PART 2: Rules

### DO
- Run everything locally with `qiskit`, `qiskit-aer`, `numpy`, `matplotlib`, `pytest`.
- Verify every circuit with `Statevector` or `Operator`.
- Write a pytest test for every function before moving on.
- Work one stage at a time and stop at each checkpoint with a short summary.
- Document every deviation from the paper (Part 6).
- Report only real results from real runs.

### DON'T
- Do NOT use `qiskit-ibm-runtime`, IBM Quantum Platform, cloud backends, API keys or tokens.
- Do NOT install extra skills, plugins or packages beyond those listed.
- Do NOT edit a test just to make it pass. Find the bug or explain the failure.
- Do NOT implement anything from Section 4 onward (Part 7).
- Do NOT copy code from other repositories. Implement from the paper.

---

## PART 3: Setup (Step 0)

```bash
mkdir sparse-isometries && cd sparse-isometries
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install qiskit qiskit-aer numpy matplotlib pytest
python -c "import qiskit, qiskit_aer, numpy, matplotlib, pytest; print(qiskit.__version__)"
mkdir -p paper src tests
# copy the PDF into paper/malvetti2021.pdf and this file into the project root
```

Layout:
```
.
├── PROJECT_GUIDE.md
├── NOTES.md                 # Stage A
├── README.md                # Stage F
├── paper/malvetti2021.pdf
├── src/
│   ├── conventions.py       # bit ordering
│   ├── utils.py             # random states, fidelity, CNOT counter
│   ├── gates.py             # mcx_on_pattern, dense SP wrapper
│   ├── pivoting.py          # classical pivoting + circuit emission
│   ├── sparse_state_prep.py # Section 2
│   ├── householder.py       # Section 3
│   └── benchmark.py         # Figure 4
└── tests/
```

For every CNOT count in this project use
`transpile(qc, basis_gates=['cx','u'], optimization_level=0)` and count `cx`.

---

## PART 4: Conventions (read before writing code)

**Qiskit is little-endian:** qubit 0 is the *rightmost* bit of a printed state, and basis
state index `i = sum(bit_q * 2**q)`.

**Our fixed choices:**
- Row register = qubits `0 .. s-1`. Block register = qubits `s .. n-1`.
- Therefore the basis index is `index = (block << s) | row`.
- The paper's `|b1 b2 b3>` (b1 leftmost) maps in the 3-qubit example to
  b1 = qubit 2 (block), b2 = qubit 1, b3 = qubit 0 (row).
- **Always write gate records using Qiskit qubit indices**, never b-labels, e.g.
  `("mcx", controls=[1, 0], pattern=[0, 1], target=2)`, where `pattern[k]` is the required
  value of `controls[k]`.
- Extracting |v~>: after pivoting into target block `t`, `v~[r] = psi[(t << s) | r]`.
  Prepare it on qubits `0..s-1` with the dense SP wrapper (little-endian matches).

---

## PART 5: Stages

### Stage A: Analysis only (no code)
Read Sections 2 and 3 (and Appendix A, Table 3). Write `NOTES.md` in plain language:
Algorithm 1, Lemma 2, Corollary 5 / Eq. (1), Lemmas 8 and 9, Eq. (2), a worked 3-qubit
pivoting example on non-zero indices {000, 011, 101, 110}, and a list of ambiguities.

Facts the notes must get right:
- Worked example: s = 2; 101 -> 001 and 110 -> 010, each by one MCX and no CNOTs; final
  non-zeros {000, 001, 010, 011}; undo in reverse order.
- Every gate acts on ALL basis states matching its controls, so all tracked indices must be
  updated, not just the moved one.
- `H_0` for n = 1 is `-Z` (= `X Z X`), not `Z`.
- The paper's CNOT counts are **upper bounds**.

**Checkpoint A: stop, human reviews NOTES.md.**

### Stage B: Helpers and conventions
1. `conventions.py`: `index_to_bits(i, n)` (qubit 0 first) and `bits_to_index(bits)`.
   Test: build a basis state with X gates and check which `Statevector` index equals 1.
2. `utils.py`:
   - random sparse state generator `(n, nnz, seed)`: random indices, random complex
     amplitudes, normalized;
   - `fidelity(circuit, target)` = `|<target|psi>|^2` via `Statevector`;
   - `count_cnots(circuit)` as defined in Part 3.
3. `gates.py`:
   - `mcx_on_pattern(qc, controls, pattern, target)`: MCX firing on a specific bit
     pattern (wrap controls whose required value is 0 in X gates). Test on all basis
     states of a small case. Handle 0 controls (plain X) and 1 control (CNOT).
   - dense SP wrapper around Qiskit `StatePreparation`: `SP|0> = |v>`. Test on random states.

**Checkpoint B: all helper tests pass.**

### Stage C: Classical pivoting (pure Python, no Qiskit gates yet)
Implement Algorithm 1 on a plain set of integer indices.
- `s = ceil(log2(nnz))`; row = qubits `0..s-1`, block = qubits `s..n-1`.
- Target block `t`: start with the block holding the most non-zero entries
  (deterministic tie-break: smallest value).
- Loop until all indices lie in block `t`:
  1. Pick the smallest-index non-zero entry `|t'>|r'>` outside the target block, and the
     smallest-index free slot `|t>|r>` inside it.
  2. Pick `c`: the lowest block qubit where `t'` and `t` differ.
  3. **Alignment CNOTs**, controlled on `c` firing on the value `c` has in `t'` (use an
     X-wrapped anti-control if that value is 0), so that `|t'>|r'>` becomes `|t''>|r>`
     where `t''` differs from `t` only on `c`. Entries in the target block are unaffected
     because they hold the other value on `c`.
  4. **One s-controlled NOT**: controls = row qubits `0..s-1` with pattern `r`,
     target = `c`. This swaps `|t''>|r>` with `|t>|r>`.
- Apply EVERY gate to ALL tracked indices (CNOT and MCX relabel every matching entry).
- Record each gate in a list using Qiskit qubit indices.
- Edge cases: `nnz = 1` (s = 0, no row qubits), `nnz = 2^n` (s = n, nothing to do),
  already-pivoted input.
- Invariants to test: number of tracked indices is constant; at the end all indices are in
  block `t`; replaying the gate list in reverse on the final set returns the original set.
- Test against the worked example from Stage A.

**Checkpoint C.**

### Stage D: Section 2, full sparse state preparation
1. Emit the recorded gate list as a Qiskit circuit (`cx`, `mcx_on_pattern`).
2. Verify with `Statevector`: the pivot circuit maps `|v>` to `|t> (x) |v~>` (extract
   `v~` as in Part 4).
3. Build the state-preparation circuit (Eq. 1):
   - start from `|0...0>`;
   - X on block qubits where `t` has a 1;
   - dense SP of `v~` on qubits `0..s-1` (skip if s = 0);
   - apply the pivot gates in **reverse order** (each gate is self-inverse).
4. Tests: fidelity ~ 1 on random sparse states over many `(n, nnz, seed)`, including all
   edge cases and `nnz` not a power of two.
5. **Benchmark (Figure 4):** n = 3..10, s = 1..4 (`nnz = 2^s`), random positions, up to
   200 trials each (fewer if slow). Report mean CNOT count and standard error. Include the
   dense baseline (Qiskit `StatePreparation`, transpiled). Plot CNOTs vs n on a log y-axis.
   Add the paper's upper bound `(n + 6s - 7 + 23/24) * 2^s` as dashed reference lines
   (note: that bound assumes clean ancillas, which we do not use).

**Checkpoint D: tests pass and the plot comes from real runs.**

### Stage E: Section 3, Householder reflections
1. `h0_circuit(n)`: `H_0 = I - 2|0..0><0..0|` = X on all qubits, multi-controlled Z
   (H, MCX, H on the last qubit), X on all qubits. For `n = 1` use `X Z X` (= `-Z`).
2. `householder_circuit(v)`: `H_v = SP_v . H_0 . SP_v^dagger` (Lemma 8). Do it first with
   dense SP, then with the sparse SP from Stage D.
3. `householder_vector(v, w)` (Eq. 2): `theta = pi - arg<v|w>` (`theta = 0` if
   `<v|w> = 0`); `u = (v - e^{i theta} w) / ||v - e^{i theta} w||`.
4. Tests (exact matrices, small n):
   - `Operator(householder_circuit(v)) == I - 2|v><v|`
   - `H_v |v> == -|v>`
   - `H_u |v> == e^{i theta} |w>` for random `v`, `w`
   - same tests with the sparse SP on sparse `v`
5. Compare dense vs sparse `H_v` CNOT counts on sparse `v` and report.

**Checkpoint E.**

### Stage F: Polish
Write `README.md`: what was implemented, how to run tests and the benchmark, the Figure 4
plot, results, known deviations (Part 6), limitations, and what was left out. Print the
Qiskit version.

---

## PART 6: Known deviations from the paper (state these in the README)
- Exact `mcx` gates are used instead of "up to a diagonal" / relative-phase decompositions,
  so CNOT counts may exceed the paper's bounds.
- Dense state preparation uses Qiskit's `StatePreparation`, not Plesch-Brukner.
- No ancilla qubits; ancilla-free multi-controlled gates cost more than the paper's
  ancilla-assisted counts.
- Section 5.2 greedy optimizations (minimal Hamming distance, sampling many qubit
  splittings) are optional and implemented only if time allows.

## PART 7: Out of scope
- Section 4 (dense and sparse isometry decompositions, fill-in, elimination strategies,
  envelopes, fixed-envelope and no-fill-in methods).
- Appendix D (permutation gate decompositions) and Appendix E (Knill-Householder).
- Section 5 (classical complexity, sparse storage formats).
- Anything requiring IBM hardware or cloud.

## PART 8: Definition of done
- `pytest` passes.
- Sparse state prep reaches fidelity ~ 1 on random sparse states for all tested sizes.
- Figure 4 style plot is generated from real runs.
- Householder tests match the exact matrix formulas.
- README is honest about deviations and limitations.
- Every function is simple enough to explain line by line.

---

## PART 9: First prompt for the coding agent

> Read `PROJECT_GUIDE.md` and `paper/malvetti2021.pdf`. Do **only Stage A**: write
> `NOTES.md` explaining Sections 2 and 3 in plain language with the worked 3-qubit
> example, following the facts listed in Stage A. Do not write any code. Stop when done.
