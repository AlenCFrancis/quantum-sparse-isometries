"""Standard Householder reflections from unitary state preparation."""

from collections.abc import Sequence

import numpy as np
from qiskit import QuantumCircuit

from .gates import dense_state_prep
from .sparse_state_prep import sparse_state_prep


def h0_circuit(n: int) -> QuantumCircuit:
    """Flip the sign of the all-zero basis state on n qubits."""
    if n < 1:
        raise ValueError("The zero-state reflection requires at least one qubit")

    circuit = QuantumCircuit(n)
    circuit.x(range(n))
    target = n - 1
    if n == 1:
        circuit.z(target)
    else:
        circuit.h(target)
        circuit.mcx(list(range(target)), target)
        circuit.h(target)
    circuit.x(range(n))
    return circuit


def householder_circuit(
    v: Sequence[complex] | np.ndarray, *, sparse: bool = False
) -> QuantumCircuit:
    """Build I - 2|v><v| using dense or sparse preparation of the unit vector v."""
    prepare = sparse_state_prep if sparse else dense_state_prep
    preparation = prepare(v)
    circuit = preparation.inverse()
    circuit.compose(h0_circuit(preparation.num_qubits), inplace=True)
    circuit.compose(preparation, inplace=True)
    return circuit


def householder_vector(
    v: Sequence[complex] | np.ndarray, w: Sequence[complex] | np.ndarray
) -> tuple[np.ndarray, float]:
    """Return the reflection vector u and phase theta such that H_u v = exp(i theta) w.

    The phase makes the adjusted overlap nonpositive, so the difference
    has norm at least sqrt(2) for unit inputs, even when w equals v.
    """
    v = np.asarray(v, dtype=complex)
    w = np.asarray(w, dtype=complex)
    if v.ndim != 1 or v.shape != w.shape:
        raise ValueError("Inputs must be vectors of the same length")
    if not np.allclose([np.linalg.norm(v), np.linalg.norm(w)], 1, atol=1e-10, rtol=0):
        raise ValueError("Both vectors must be normalized")

    overlap = np.vdot(v, w)
    theta = 0.0 if overlap == 0 else float(np.pi - np.angle(overlap))
    difference = v - np.exp(1j * theta) * w
    return difference / np.linalg.norm(difference), theta
