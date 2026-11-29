# Sparse state preparation and Householder reflections

Stage A reading notes for Sections 2 and 3, Table 3, and Appendix A of Malvetti, Iten & Colbeck, *Quantum Circuits for Sparse Isometries* (2021). [Local paper](paper/malvetti2021.pdf) · [Published paper](https://quantum-journal.org/papers/q-2021-03-15-412/)

## Section 2 · Pivoting and state preparation

A state on $n$ qubits has $2^n$ complex amplitudes, one per computational basis state. Its **support** is the set of indices with nonzero amplitudes, and `nnz` is the size of that set. Let `s = ceil(log2(nnz))`, the smallest number of qubits with at least `nnz` basis states. The low `s` qubits store the row within a block, and the high `n - s` qubits store the block number. In Qiskit, qubit 0 is the rightmost printed bit, so `index = (block << s) | row`.

### Algorithm 1 and Lemma 2

1. Choose a target block `t`. The guide picks the block with the most occupied rows, breaking ties by smallest block number.
2. Pick an occupied entry `(t′, r′)` outside `t` and an empty entry `(t, r)` inside it. There is room because each block has `2^s ≥ nnz` slots. The guide picks the smallest index in each case.
3. Pick the lowest block qubit `c` where `t′` and `t` differ. Use it to control flips on the other qubits where the source differs from the destination. Trigger the flips on the value `c` has in the source. If that value is 0, put X gates on `c` before and after the controlled flip. This aligns the source with `(t, r)` everywhere except `c`. Every entry in `t` has the other value on `c` and is untouched by alignment.
4. Flip `c` with a multi-controlled X (MCX) conditioned on the row qubits matching `r`. This swaps the aligned source with the empty destination. Every gate acts on all basis states matching its controls. The MCX can also swap pairs in other blocks, so apply every gate to **all** tracked indices, carrying the complex amplitudes along when tracking the full state.
5. Repeat until all occupied entries are in `t`. Each iteration fills one slot in `t` and preserves its previously occupied slots. The total support size stays fixed because every gate permutes basis states.

Lemma 2 says the pivot circuit `Piv_v` leaves the block qubits in a fixed basis state and the row qubits in a state `ṽ`. In symbols, $\mathrm{Piv}_v|v\rangle=|t\rangle\otimes|\tilde v\rangle$. Each insertion uses at most `n - 1` alignment CNOTs and one `s`-controlled X. Multiplying that per-insertion cost by `nnz` gives the lemma's upper bound once the MCX is decomposed. If the support already fits in a block, pivoting is the identity. That includes `s = n` (only one block) and `nnz = 1` with the guide's choice of target (one occupied block and no row qubits).

### Worked three-qubit example

Start with support **{000, 011, 101, 110}**. Here `s = 2`, so `q2` is the block bit and the printed row bits are `q1 q0`. Both blocks have two occupied entries, so choose block 0.

| Gate | Controls in Qiskit order | Target | Basis pair swapped | Support after the gate |
| --- | --- | --- | --- | --- |
| 1 | `[q1, q0]` with pattern `[0, 1]` | `q2` | `101 ↔ 001` | {000, 001, 011, 110} |
| 2 | `[q1, q0]` with pattern `[1, 0]` | `q2` | `110 ↔ 010` | {000, 001, 010, 011} |

Each source already has the destination row, so each move takes one MCX and zero alignment CNOTs. The MCX gates themselves have a CNOT cost when decomposed. If the original amplitudes at `000, 011, 101, 110` are `a, b, c, d`, the pivoted row vector in index order is `[a, c, d, b]`. To undo pivoting, apply gate 2 and then gate 1. Each gate undoes itself because flipping the same target twice restores it.

### Corollary 5 and Eq. (1)

The paper writes Eq. (1) with the target block labeled zero. It first prepares the row state from zero and then applies $(\Delta\mathrm{Piv}_v)^\dagger$. Here $\Delta$ is an optional diagonal unitary that changes amplitude phases while leaving the occupied indices in place. When a decomposition introduces these phases, the row state must include them so that the inverse cancels them.

The guide uses an exact permutation, so $\Delta=I$. Starting from all-zero qubits, apply X to the block bits that are 1 in `t`, prepare `ṽ` on the row qubits, and then undo the pivot gates in reverse order. Corollary 5 bounds the CNOT cost by the cost of pivoting up to a diagonal plus the cost of dense preparation on `s` qubits. Setting the block bits uses only single-qubit gates.

## Section 3 · Householder reflections

The reflection $H_v=I-2|v\rangle\langle v|$ flips the sign of the component along the unit vector $|v\rangle$ and preserves every component orthogonal to it. The generalized version multiplies the component along $|v\rangle$ by $e^{i\phi}$. The standard reflection uses $\phi=\pi$.

**Lemma 8.** If $\mathrm{SP}_v|0\rangle=|v\rangle$, first run $\mathrm{SP}_v^\dagger$ to express the input in coordinates where the direction $|v\rangle$ is $|0\rangle$. Apply $H_0$ to flip that component, then run $\mathrm{SP}_v$ to return to the original coordinates. This gives $H_v=\mathrm{SP}_v H_0\mathrm{SP}_v^\dagger$, with the rightmost factor applied first. The same construction works with $H_0^\phi$ for a generalized reflection. Sparse preparation can reduce the cost of both preparation circuits when $|v\rangle$ is sparse.

**Lemma 9.** The generalized zero-state reflection $H_0^\phi$ applies a phase only to the all-zero basis state, using an $(n-1)$-controlled single-qubit gate. For the standard case, apply X on every qubit, apply a Z to the last qubit controlled on the others all being 1, then apply X on every qubit again. The controlled Z is an MCX with a Hadamard before and after it on the target because $HXH=Z$. The X and Hadamard gates add zero CNOTs, so the cost is the cost of the underlying MCX. For one qubit, $H_0=XZX=-Z=\operatorname{diag}(-1,1)$.

**Eq. (2) and Appendix A.** Given unit states $|v\rangle$ and $|w\rangle$, let $a=\langle v|w\rangle$. Choose $\theta=\pi-\arg(a)$ when $a\ne 0$ and $\theta=0$ when $a=0$. Normalize the difference $|d\rangle=|v\rangle-e^{i\theta}|w\rangle$ to get $|u\rangle$. With this choice, $e^{i\theta}a=-|a|$, including the zero-overlap case, so $\|d\|^2=2(1+|a|)$ and $\langle d|v\rangle=1+|a|$. Therefore $2|u\rangle\langle u|v\rangle=|d\rangle$, and subtracting that component gives $H_u|v\rangle=e^{i\theta}|w\rangle$. The denominator is at least $\sqrt{2}$ for unit inputs, even when the states coincide. Appendix A also derives a generalized reflection that maps directly to $|w\rangle$. Its unphased difference can become very small when the inputs nearly coincide.

## Table 3 · Reading the CNOT bounds

Table 3 is in Section 3. Appendix A supplies the reflection derivation. The table lists **upper bounds** for particular gate decompositions. For example, a `k`-controlled NOT has a bound of `6k - 6` for `k ≥ 2` with `floor(k/2) - 1` clean ancillas, and `16k - 8` with one dirty ancilla. A clean ancilla starts in a known basis state and is restored to it. A dirty ancilla can start in an unknown state and must also be restored. Zero controls give an X with zero CNOTs, and one control gives a CNOT. Later measurements will count the CNOTs Qiskit actually emits in the `cx, u` basis at optimization level 0.

## Ambiguities and implementation choices

- **Ceiling versus floor.** Lemma 2 and Corollary 5 say ceiling, while the captions of Tables 1 and 2 print floor. Use ceiling because a floor-sized block would have only four slots for five amplitudes.
- **Lemma 9 notation.** The statement begins with $H_v^\phi$, but its proof constructs the controlled gate for $H_0^\phi$. Use Lemma 8 to obtain the reflection for a general vector. In the all-zero construction, the controls trigger on zeros, or on ones after the surrounding X gates.
- **Free choices in Algorithm 1.** The paper permits different qubit splits, blocks and move orders. Use the guide's low bits for rows and its deterministic choices for the block, source, destination, and control.
- **Cost comparison.** The implementation will use exact MCX gates, no extra ancillas, and Qiskit `StatePreparation` in place of the paper's dense preparation method. The Figure 4 reference bound uses the paper's decomposition assumptions. For `s = 1`, the literal clean-ancilla formula in Table 3 is outside its stated domain, and a one-control NOT is directly a CNOT.
- **Floating-point inputs.** The paper defines support and zero overlap exactly. Any numerical tolerance used later needs to be documented because dropping a small nonzero amplitude changes the state. For a singleton support, skipping row preparation gives fidelity one, while matching the exact state vector also requires retaining the original amplitude as a circuit global phase. That phase cancels in the Householder conjugation.
