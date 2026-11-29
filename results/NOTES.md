# Stage D benchmark notes

The [saved benchmark](cnots.csv) uses 200 trials per sparse point, with seed 2026. It checks each sparse state and one dense baseline per width before counting CNOTs, stopping if fidelity is below `1 - 1e-9`. Dense rows have a blank `s` because they serve every sparse series at that width, and a blank standard error because each uses one observation.

## Fixed-state comparison at one and two block qubits

I generated one normalized complex state per `s` with `random_sparse_state(s + 1, 2**s, seed=2026)`. For the wider circuit I copied the amplitudes into the low half of the vector and filled the high half with zeros. This adds a high qubit in state zero while keeping the support indices, pivot gates, and row state fixed. The supports were:

- `s=3` — `[0, 1, 4, 5, 6, 7, 11, 14]`
- `s=4` — `[0, 1, 3, 5, 7, 8, 9, 10, 12, 14, 16, 20, 22, 27, 29, 30]`

For comparison I also synthesized a single MCX on controls `0..s-1` and target `s`, with the high wire idle when present. All reported default counts use Qiskit 2.6.2 with `transpile(qc, basis_gates=['cx','u'], optimization_level=0)`. No MCX remains after translation to that basis.

| s | n | Full prep before transpile (MCX / CX / X / StatePreparation) | Full prep after (CX / U) | Isolated MCX after (CX / U) | Added wire used after transpile |
|--:|--:|--:|--:|--:|:--|
| 3 | 4 | 2 / 2 / 6 / 1 | 34 / 47 | 14 / 17 | No added wire |
| 3 | 5 | 2 / 2 / 6 / 1 | 30 / 55 | 12 / 21 | q4, in both circuits |
| 4 | 5 | 6 / 3 / 20 / 1 | 230 / 449 | 36 / 69 | No added wire |
| 4 | 6 | 6 / 3 / 20 / 1 | 122 / 245 | 18 / 35 | q5, in both circuits |

Each isolated input contains one MCX and zero CX. I inspected the qubit operands of the transpiled instructions and checked the four compiled full preparations using statevector fidelity. Each gave fidelity one to numerical precision.

**Does Qiskit use the idle wire?** Yes, in both measured `n=s+2` cases. The extra wire had no input instructions and appeared in the output for both the isolated MCX and the full preparation. The isolated test shows that the CNOT reduction can occur with all other input gates held fixed. I also compared the isolated operators column by column. With the default `qubits_initially_zero=True`, the circuit agreed with the original on all inputs where the new high qubit started at zero, within absolute error `6e-15`. On inputs where it started at one, the maximum difference was about 1. With `qubits_initially_zero=False`, the isolated counts became 14 CX / 17 U for `s=3` and 20 CX / 34 U for `s=4`, with agreement on the full operator within `6e-15`. The default reduction therefore relies on treating the idle wire as clean in these examples.

**Comparison with Remark 4.** At `n=s+1` with zero added ancillas, an `s`-controlled X uses every wire. Remark 4 explains that the ancilla-assisted MCX decompositions discussed there need more wires and gives alternative bounds for the no-spare case. The measurements agree with the wire-availability distinction. The Qiskit counts are measurements for its own synthesis and do not identify a decomposition from the paper. [Malvetti, Iten & Colbeck, Remark 4](../paper/malvetti2021.pdf#page=4)

**Saved averages.** Among the 200-trial means, `s=3` rises from 52.435 CNOTs at `n=4` to 75.73 at `n=5`. For `s=4` the mean falls from 270.575 at `n=5` to 233.65 at `n=6`. The fixed-state measurement isolates the effect of an idle wire. The independently sampled aggregate means also include changes in support patterns, and this probe does not quantify their contribution.
