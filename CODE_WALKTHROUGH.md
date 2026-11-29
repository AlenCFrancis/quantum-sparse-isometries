# Code walkthrough

Start with the [worked three-qubit example](NOTES.md) and the [paper](paper/malvetti2021.pdf). Qiskit qubit 0 is the low bit of a basis index. With `s` row qubits, `index >> s` gives the block and `index & ((1 << s) - 1)` gives the row. A gate's `controls` and `pattern` are paired in the order they are recorded.

## `src/pivoting.py`

- **`ControlledFlip.apply(index)`** takes a basis index and returns its position after the gate. It checks each required control bit and toggles the target bit with XOR when all controls match. It leaves the index unchanged otherwise. This is the classical action of the gates in Section 2, Algorithm 1 and Lemma 2.
- **`pivot_support(indices, n)`** takes the occupied indices of an `n`-qubit state. It chooses the most occupied block, breaking ties by lowest block number. It repeatedly aligns the smallest outside index with the smallest free slot, then uses a row-controlled X to swap into that slot. Each gate updates the entire support. The returned `PivotResult` gives the target block, row width, final support, and gate records in execution order. This implements Section 2, Algorithm 1 and Lemma 2 with fixed ordering choices.

## `src/sparse_state_prep.py`

- **`pivot_circuit(n, gates)`** takes a width and an iterable of gate records. It builds an `n`-qubit Qiskit circuit by emitting each record in order through `mcx_on_pattern`. This gives an exact circuit for the permutation in Section 2, Lemma 2.
- **`sparse_state_prep(state)`** takes a normalized vector whose length is a power of two and returns a circuit that prepares it from zero. It finds the exact nonzero support, follows the pivot records to place each complex amplitude into the compact row vector, sets the target block bits, and prepares the row. With one occupied index, it records the amplitude's phase as a circuit global phase. Reversing the self-inverse pivot gates distributes the amplitudes back to their original positions. This implements Section 2, Corollary 5 and Eq. (1) with an exact pivot permutation.

## `src/householder.py`

- **`h0_circuit(n)`** takes a positive qubit count and returns a circuit that gives only the all-zero basis state a minus sign. The first layer of X gates maps zero to all ones. The controlled Z flips the phase there and the final X layer restores the basis labels. The controlled Z is an MCX between Hadamards on its target. For one qubit the sequence is `X Z X`, which gives `diag(-1, 1)`. This is the standard-reflection case of Section 3, Lemma 9.
- **`householder_circuit(v, sparse=False)`** takes a normalized state and a preparation choice and returns the circuit for $H_v=I-2|v\rangle\langle v|$. In execution order it applies inverse preparation, `H0`, then preparation. Any phase from the preparation cancels with its inverse. This is Section 3, Lemma 8.
- **`householder_vector(v, w)`** takes two normalized vectors of the same shape and returns `(u, theta)` such that $H_u v=e^{i\theta}w$. It uses the complex inner product to choose `theta`, then normalizes the phased difference. For zero overlap it chooses `theta=0`. The chosen phase makes the squared difference norm $2(1+|\langle v|w\rangle|)$, so equal normalized inputs are safe. This is Section 3, Eq. (2), derived in Appendix A.

## `src/gates.py`

- **`mcx_on_pattern(qc, controls, pattern, target)`** takes an existing circuit, control indices, required bits, and a target. It modifies the circuit in place and returns `None`. It surrounds the controlled gate with X gates on controls that need to be zero. It emits X for zero controls, CX for one control, and MCX otherwise. This realizes the controlled flips in Section 2, Algorithm 1 and Lemma 2.
- **`dense_state_prep(state)`** takes a one-dimensional amplitude vector and returns a circuit containing Qiskit's unitary `StatePreparation`. The sparse implementation uses it on the row state; the dense path uses it on the whole state. It fills the state-preparation role in Section 2, Eq. (1) and Section 3, Lemma 8, using Qiskit's synthesis.

## `src/utils.py`

- **`random_sparse_state(n, nnz, seed=None)`** takes a width, support size, and optional random seed. It selects unique indices, draws complex amplitudes, and returns a normalized dense array with zeros elsewhere. This supplies benchmark inputs for the Section 2 Figure 4 comparison.
- **`fidelity(circuit, target)`** takes a preparation circuit and a target vector and returns the squared magnitude of their statevector overlap. An ideal normalized preparation gives one even if it differs by a global phase. This checks the preparation property in Section 2, Eq. (1). The Householder tests additionally compare complex matrices directly.
- **`count_cnots(circuit)`** takes a circuit, transpiles to `cx` and `u` at optimization level zero, and returns the number of `cx` gates. It measures the cost used in the Section 2 Figure 4 comparison and the Section 3 reflection comparison. The synthesis choice can affect the measured count.

## Interview questions

- **Why use `ceil(log2(nnz))`?** A block needs at least one slot per occupied amplitude, and `s` qubits provide `2**s` slots.
- **Why update every occupied index after a move?** The physical gate acts on every matching basis state. Updating only the chosen source would lose track of other moved entries.
- **Why reverse the pivot records?** Each controlled flip is self-inverse. To invert a sequence, undo the last operation first.
- **How are open controls implemented?** X gates before and after the controlled operation turn a zero condition into a one condition and restore the control bit.
- **Why does the reflection begin with inverse preparation?** That maps the reflected direction to zero so `H0` flips exactly its component before preparation maps back.
- **What happens when `v=w` in Eq. (2)?** The phase is π, the difference is `2*v`, and the reflection sends `v` to `-v`.
- **Why compare matrices as well as fidelity?** Fidelity checks the prepared state up to global phase. Comparing the full complex operator checks every basis action and the exact sign.
- **Why can an idle wire change the CNOT count?** Synthesis can use it as workspace for an MCX. See the measured cases in [the benchmark notes](results/NOTES.md).
