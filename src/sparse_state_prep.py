"""Sparse state preparation by reversing a basis permutation."""

from collections.abc import Iterable, Sequence

import numpy as np
from qiskit import QuantumCircuit

from .gates import dense_state_prep, mcx_on_pattern
from .pivoting import ControlledFlip, pivot_support


def pivot_circuit(n: int, gates: Iterable[ControlledFlip]) -> QuantumCircuit:
    """Emit classical gate records as an exact circuit in execution order."""
    circuit = QuantumCircuit(n)
    for gate in gates:
        mcx_on_pattern(circuit, gate.controls, gate.pattern, gate.target)
    return circuit


def sparse_state_prep(state: Sequence[complex] | np.ndarray) -> QuantumCircuit:
    """Prepare a normalized state from zero using its exact nonzero support."""
    amplitudes = np.asarray(state, dtype=complex)
    dimension = amplitudes.size
    if amplitudes.ndim != 1 or dimension == 0 or dimension & (dimension - 1):
        raise ValueError("State must be a vector of power-of-two length")
    if not np.isclose(np.linalg.norm(amplitudes), 1, atol=1e-10, rtol=0):
        raise ValueError("State must be normalized")

    n = dimension.bit_length() - 1
    support = set(np.flatnonzero(amplitudes).tolist())
    pivot = pivot_support(support, n)
    s = pivot.row_qubits
    block_start = pivot.target_block << s
    row_state = np.zeros(1 << s, dtype=complex)
    for index in support:
        destination = index
        for gate in pivot.gates:
            destination = gate.apply(destination)
        row_state[destination - block_start] = amplitudes[index]

    circuit = QuantumCircuit(n)
    for qubit in range(s, n):
        if (block_start >> qubit) & 1:
            circuit.x(qubit)
    if s:
        circuit.compose(dense_state_prep(row_state), qubits=list(range(s)), inplace=True)
    else:
        # With no row qubits, the sole amplitude contributes a global phase.
        circuit.global_phase = np.angle(row_state[0])
    circuit.compose(pivot_circuit(n, reversed(pivot.gates)), inplace=True)
    return circuit
