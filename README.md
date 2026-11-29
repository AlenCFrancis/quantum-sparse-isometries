# Sparse state preparation and Householder reflections

## Overview

This project implements sparse state preparation from Section 2 and standard Householder reflections from Section 3 of Malvetti, Iten & Colbeck, *Quantum Circuits for Sparse Isometries* (2021). Section 4 and the appendix algorithms are outside the implementation scope. The circuits, tests, and benchmarks run locally. [Paper](paper/malvetti2021.pdf) · [Code walkthrough](CODE_WALKTHROUGH.md)

## Setup and how to run

The saved results were produced with **Python 3.14.6**, **Qiskit 2.6.2**, and **Qiskit Aer 0.18.4**. The [environment record](results/environment.txt) gives the exact benchmark command. From the project root in PowerShell, create a virtual environment if needed and install the pinned dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -m src.benchmark --trials 200 --seed 2026 --verify-fidelity --output-dir results
```

The benchmark command rewrites the saved state-preparation CSV and plot.

## Method

**Sparse preparation.** With `nnz` nonzero amplitudes, use `s = ceil(log2(nnz))` low qubits for rows and the remaining high qubits for blocks. Pivoting uses controlled bit flips to move occupied entries into one block. Set the block bits, densely prepare the compressed state on the `s` row qubits, then undo the pivot gates in reverse order. This gives the original amplitudes in their original locations. [Algorithm 1 and Eq. (1) notes](NOTES.md)

**Householder reflections.** For $H_v=\mathrm{SP}_v H_0\mathrm{SP}_v^\dagger$, run inverse preparation, flip the phase of the zero basis state with $H_0$, then run preparation. Either the dense or sparse preparation path gives the same reflection. To map $v$ to a phased $w$, Eq. (2) chooses $\theta=\pi-\arg\langle v|w\rangle$, taking $\theta=0$ at zero overlap, and normalizes $v-e^{i\theta}w$ to obtain the reflection direction. [Lemma 8 and Eq. (2) notes](NOTES.md)

## State-preparation results

The Figure 4 style benchmark uses **200 trials per sparse point**, with seed **2026**. It verified statevector fidelity before counting CNOTs on every circuit, for **6,200 sparse checks and eight dense checks**. The benchmark draws one fully populated dense state per width because the dense baseline is treated as a width-dependent synthesis cost. A spot check with seeds 3, 19, and 42 gave the same dense counts at each tested width (4, 6, and 10 qubits). This baseline convention applies to the state-preparation plot. Counts use the `cx, u` basis at optimization level 0. Error bars represent one standard error. [Full CSV](results/cnots.csv)

![Log-scale CNOT counts for sparse and dense state preparation with paper reference curves](results/cnots.png)

The state-preparation CNOT counts assume an all-zero input, $|0\ldots0\rangle$.

| Qubits | Nonzeros | Sparse mean CNOTs | Dense CNOTs at that width |
|---:|---:|---:|---:|
| 4 | 8 | 52.435 | 11 |
| 5 | 16 | 270.575 | 26 |
| 6 | 16 | 233.65 | 57 |
| 10 | 2 | 5.02 | 1,013 |
| 10 | 4 | 30.445 | 1,013 |
| 10 | 8 | 118.58 | 1,013 |
| 10 | 16 | 341.365 | 1,013 |

## Householder results

For Householder CNOT counts, **cite the arbitrary-input CSV**. It uses `qubits_initially_zero=False` because a reflection can act on any input state. The original CSV used Qiskit's default, `qubits_initially_zero=True`, and is retained for reference. Recompiling changed 14 sparse counts by 2–8 CNOTs each. Every dense count stayed the same. [Arbitrary-input CSV](results/householder_cnots_arbitrary_input.csv) · [Original CSV](results/householder_cnots.csv)

Each pair compares dense and sparse preparation of the same sparse vector. The dense baseline in the state-preparation plot uses fully populated vectors and one measurement per width. In this Householder comparison, Qiskit's dense synthesis receives a sparse vector, so its CNOT count can vary across inputs even at a fixed width and support size. The Householder sample covers 6–10 qubits and 2, 4, or 8 nonzero amplitudes with three seeds per point (3, 19, and 42). Sparse used fewer CNOTs in 42 of 45 comparisons. At 6 qubits with 8 nonzeros, dense used 196 CNOTs and sparse used 244–262 across the three seeds. At 10 qubits with 2 nonzeros and seed 42, the counts were 2,280 dense and 298 sparse.

Remark 20 identifies $H_0$ as the dominant CNOT cost for very sparse isometries on small registers. The reflection measurements illustrate the same cost contribution. In the 10-qubit, two-nonzero example above, the standalone $H_0$ transpiled to 290 CNOTs, close to the sparse reflection's 298. [Remark 20](paper/malvetti2021.pdf#page=8)

## Sparse means rise for s = 3 and dip at n = s + 2 for s = 4

A fixed state was zero-padded to add one idle wire. The `s=3` example fell from 34 to 30 CNOTs for full preparation and from 14 to 12 for an isolated MCX. The `s=4` example fell from 230 to 122 for full preparation and from 36 to 18 for the isolated MCX. Qiskit used the idle wire in both padded cases and the isolated default decomposition relied on that wire starting at zero. This agrees with Remark 4's distinction between having a spare wire and using every wire in the MCX. Across the saved benchmark widths the `s=3` mean rises monotonically. Of these two series, only `s=4` dips at `n=s+2`, falling from 270.575 at `n=5` to 233.65 at `n=6`. [Measurement procedure and gate counts](results/NOTES.md)

## Known deviations

- Pivoting uses exact MCX gates in place of phase-relaxed decompositions. The code allocates no dedicated ancilla wires. Qiskit can use existing idle wires, as measured above. The paper's plotted reference formula assumes clean ancillas and uses its own decompositions.
- Dense preparation uses Qiskit's `StatePreparation` in place of Plesch–Brukner. The dense baseline and crossover points can differ from the paper's.
- The fixed low-bit row split selects the most populated block, breaking ties by lowest index. The code uses the smallest available source and destination indices. It implements neither Section 5.2 search over qubit splits nor its minimum-Hamming-distance insertion optimization. [Pivoting code](src/pivoting.py)

## Limitations and future work

Inputs are full statevectors, so their storage grows as $2^n$ even when few amplitudes are occupied. The results measure compiled gate counts on local simulations. Extending the project to Section 4 would add sparse isometry decomposition and require choosing elimination orders that control fill-in.

## Tests

The full suite passed **152 tests** on Python 3.14.6. Coverage includes indexing and controlled gates, pivot support and reversibility, preparation of complex amplitudes, benchmark aggregation and verification, and phase-sensitive Householder matrix comparisons. The worked-example test checks the exact two gate records, both intermediate supports, the final support, and end-to-end preparation fidelity.

A local Python 3.12.14 interpreter was found, but its test command stopped before collection because pytest and the project dependencies were absent. Offline dependency resolution could not find the pinned NumPy release. Python 3.12 compatibility remains unverified. No Python 3.11 interpreter was found.
