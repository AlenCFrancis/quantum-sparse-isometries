import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator, Statevector

from src.gates import dense_state_prep, mcx_on_pattern
from src.utils import random_sparse_state


@pytest.mark.parametrize(
    ("controls", "pattern", "target"),
    [
        ([], [], 0),
        ([2], [0], 1),
        ([0], [1], 2),
        ([2, 0], [0, 1], 1),
        ([0, 2], [0, 0], 1),
    ],
)
def test_pattern_control_on_every_basis_state(controls, pattern, target):
    circuit = QuantumCircuit(3)
    mcx_on_pattern(circuit, controls, pattern, target)

    expected = np.zeros((8, 8), dtype=complex)
    for index in range(8):
        matches = all((index >> q) & 1 == bit for q, bit in zip(controls, pattern))
        output = index ^ (1 << target) if matches else index
        expected[output, index] = 1

    np.testing.assert_allclose(Operator(circuit).data, expected, atol=1e-12)


@pytest.mark.parametrize(
    ("controls", "pattern", "target"),
    [([0], [], 1), ([0], [2], 1), ([0, 0], [1, 1], 1), ([0], [0], 0), ([3], [0], 1)],
)
def test_invalid_pattern_gate_does_not_modify_circuit(controls, pattern, target):
    circuit = QuantumCircuit(3)
    with pytest.raises(ValueError):
        mcx_on_pattern(circuit, controls, pattern, target)
    assert len(circuit.data) == 0


@pytest.mark.parametrize(("n", "nnz", "seed"), [(1, 2, 1), (2, 4, 2), (3, 8, 3), (3, 3, 4)])
def test_dense_state_prep_matches_amplitudes_and_can_be_inverted(n, nnz, seed):
    target = random_sparse_state(n, nnz, seed)
    circuit = dense_state_prep(target)

    prepared = Statevector.from_instruction(circuit)
    np.testing.assert_allclose(prepared.data, target, atol=1e-12)
    zero = Statevector.from_int(0, 2**n)
    np.testing.assert_allclose(prepared.evolve(circuit.inverse()).data, zero.data, atol=1e-12)


def test_dense_state_prep_rejects_a_matrix():
    with pytest.raises(ValueError):
        dense_state_prep(np.array([[1, 0]]))
