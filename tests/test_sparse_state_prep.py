import numpy as np
import pytest
from qiskit.quantum_info import Statevector

from src.pivoting import pivot_support
from src.sparse_state_prep import pivot_circuit, sparse_state_prep
from src.utils import fidelity, random_sparse_state


def test_pivot_circuit_moves_amplitudes_into_the_target_block():
    state = np.zeros(8, dtype=complex)
    state[[0, 4, 5, 7]] = np.array([1j, 2, -3j, -4]) / np.sqrt(30)
    pivot = pivot_support({0, 4, 5, 7}, n=3)
    actual = Statevector(state).evolve(pivot_circuit(3, pivot.gates)).data
    row = state[[4, 5, 0, 7]]
    np.testing.assert_allclose(actual, np.kron([0, 1], row), atol=1e-12)


@pytest.mark.parametrize(
    ("n", "nnz"), [(0, 1), (1, 1), (1, 2), (3, 1), (3, 3), (3, 8), (5, 4), (6, 7), (8, 16)]
)
@pytest.mark.parametrize("seed", [0, 13, 27])
def test_sparse_state_prep_matches_amplitudes_and_fidelity(n, nnz, seed):
    target = random_sparse_state(n, nnz, seed)
    circuit = sparse_state_prep(target)
    assert fidelity(circuit, target) == pytest.approx(1, abs=1e-12)
    prepared = Statevector.from_instruction(circuit)
    np.testing.assert_allclose(prepared.data, target, atol=1e-12)


def test_sparse_state_prep_with_support_already_in_a_nonzero_block():
    target = np.zeros(8, dtype=complex)
    target[[4, 5]] = [0.6j, -0.8]
    prepared = Statevector.from_instruction(sparse_state_prep(target))
    np.testing.assert_allclose(prepared.data, target, atol=1e-12)


@pytest.mark.parametrize("state", [[], [[1, 0]], [1, 0, 0], [1, 1], [np.nan, 0]])
def test_sparse_state_prep_rejects_invalid_states(state):
    with pytest.raises(ValueError):
        sparse_state_prep(state)
