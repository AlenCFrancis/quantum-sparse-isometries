import numpy as np
import pytest
from qiskit import QuantumCircuit

from src.utils import count_cnots, fidelity, random_sparse_state


@pytest.mark.parametrize(("n", "nnz"), [(0, 1), (3, 1), (4, 5), (3, 8)])
def test_random_sparse_state_has_requested_support_and_norm(n, nnz):
    state = random_sparse_state(n, nnz, seed=19)

    assert state.shape == (2**n,)
    assert np.iscomplexobj(state)
    assert np.count_nonzero(state) == nnz
    assert np.linalg.norm(state) == pytest.approx(1)
    np.testing.assert_array_equal(state, random_sparse_state(n, nnz, seed=19))


@pytest.mark.parametrize(("n", "nnz"), [(3, 0), (3, 9), (-1, 1)])
def test_random_sparse_state_rejects_invalid_sizes(n, nnz):
    with pytest.raises(ValueError):
        random_sparse_state(n, nnz)


def test_fidelity_with_complex_phase_and_partial_overlap():
    circuit = QuantumCircuit(1)
    circuit.h(0)
    circuit.s(0)

    target = np.array([1, 1j]) / np.sqrt(2)
    orthogonal = np.array([1, -1j]) / np.sqrt(2)
    assert fidelity(circuit, 1j * target) == pytest.approx(1)
    assert fidelity(circuit, orthogonal) == pytest.approx(0)
    assert fidelity(circuit, np.array([1, 0])) == pytest.approx(0.5)


def test_fidelity_rejects_mismatched_target_dimension():
    with pytest.raises(ValueError):
        fidelity(QuantumCircuit(1), np.array([1, 0, 0, 0]))


def test_count_cnots_keeps_unoptimized_gates_and_decomposes_swap():
    circuit = QuantumCircuit(2)
    circuit.h(0)
    assert count_cnots(circuit) == 0

    circuit.cx(0, 1)
    circuit.cx(0, 1)
    assert count_cnots(circuit) == 2

    circuit.swap(0, 1)
    assert count_cnots(circuit) == 5
