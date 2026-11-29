"""Generate states and measure circuit accuracy and CNOT cost."""

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector


def random_sparse_state(n: int, nnz: int, seed: int | None = None) -> np.ndarray:
    """Return a normalized n-qubit vector with nnz randomly occupied indices."""
    if n < 0 or not 1 <= nnz <= (1 << n):
        raise ValueError("nnz must be between 1 and the number of basis states")

    rng = np.random.default_rng(seed)
    dimension = 1 << n
    indices = rng.choice(dimension, size=nnz, replace=False)
    amplitudes = rng.standard_normal(nnz) + 1j * rng.standard_normal(nnz)
    state = np.zeros(dimension, dtype=complex)
    state[indices] = amplitudes / np.linalg.norm(amplitudes)
    return state


def fidelity(circuit: QuantumCircuit, target: np.ndarray) -> float:
    """Return the squared overlap with a normalized target state."""
    prepared = Statevector.from_instruction(circuit).data
    target = np.asarray(target)
    if target.shape != prepared.shape:
        raise ValueError("Target must be a vector matching the circuit dimension")
    return float(abs(np.vdot(target, prepared)) ** 2)


def count_cnots(circuit: QuantumCircuit) -> int:
    """Count CX gates after transpiling to the project basis without optimization."""
    compiled = transpile(circuit, basis_gates=["cx", "u"], optimization_level=0)
    return compiled.count_ops().get("cx", 0)
