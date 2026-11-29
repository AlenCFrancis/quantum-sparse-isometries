"""Gate helpers for exact pivoting and dense state preparation."""

from collections.abc import Sequence

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import StatePreparation


def mcx_on_pattern(
    qc: QuantumCircuit,
    controls: Sequence[int],
    pattern: Sequence[int],
    target: int,
) -> None:
    """Flip target when controls match the corresponding bits in pattern."""
    if len(controls) != len(pattern) or any(bit not in (0, 1) for bit in pattern):
        raise ValueError("Provide one binary pattern value for each control")
    qubits = [*controls, target]
    if len(set(qubits)) != len(qubits) or any(
        not 0 <= qubit < qc.num_qubits for qubit in qubits
    ):
        raise ValueError("Controls and target must be distinct circuit qubit indices")

    zero_controls = [qubit for qubit, bit in zip(controls, pattern) if bit == 0]
    for qubit in zero_controls:
        qc.x(qubit)

    if len(controls) == 0:
        qc.x(target)
    elif len(controls) == 1:
        qc.cx(controls[0], target)
    else:
        qc.mcx(list(controls), target)

    for qubit in zero_controls:
        qc.x(qubit)


def dense_state_prep(state: Sequence[complex] | np.ndarray) -> QuantumCircuit:
    """Return a unitary circuit that prepares the normalized state from zero."""
    amplitudes = np.asarray(state, dtype=complex)
    if amplitudes.ndim != 1:
        raise ValueError("State amplitudes must be a one-dimensional vector")
    gate = StatePreparation(amplitudes)
    circuit = QuantumCircuit(gate.num_qubits)
    circuit.append(gate, circuit.qubits)
    return circuit
