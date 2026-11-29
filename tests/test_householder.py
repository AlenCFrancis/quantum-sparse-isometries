import numpy as np
import pytest
from qiskit.quantum_info import Operator, Statevector

from src.householder import h0_circuit, householder_circuit, householder_vector
from src.utils import random_sparse_state


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_h0_flips_only_the_zero_basis_state(n):
    expected = np.eye(1 << n)
    expected[0, 0] = -1
    np.testing.assert_allclose(Operator(h0_circuit(n)).data, expected, atol=1e-12)


def test_h0_requires_at_least_one_qubit():
    with pytest.raises(ValueError):
        h0_circuit(0)


@pytest.mark.parametrize("sparse", [False, True])
@pytest.mark.parametrize(("n", "nnz"), [(1, 1), (1, 2), (3, 3), (4, 5), (4, 16)])
def test_householder_matches_exact_matrix_and_negates_v(n, nnz, sparse):
    v = random_sparse_state(n, nnz, seed=51)
    circuit = householder_circuit(v, sparse=sparse)

    expected = np.eye(1 << n) - 2 * np.outer(v, v.conj())
    np.testing.assert_allclose(Operator(circuit).data, expected, atol=1e-12)
    np.testing.assert_allclose(Statevector(v).evolve(circuit).data, -v, atol=1e-12)


@pytest.mark.parametrize("sparse", [False, True])
@pytest.mark.parametrize("seed", [1, 7, 17])
def test_householder_vector_maps_v_to_phased_w(sparse, seed):
    nnz = 3 if sparse else 16
    v = random_sparse_state(4, nnz, seed)
    w = random_sparse_state(4, nnz, seed + 1)
    u, theta = householder_vector(v, w)

    assert np.linalg.norm(u) == pytest.approx(1)
    assert np.exp(1j * theta) * np.vdot(v, w) == pytest.approx(-abs(np.vdot(v, w)))
    reflected = Statevector(v).evolve(householder_circuit(u, sparse=sparse)).data
    np.testing.assert_allclose(reflected, np.exp(1j * theta) * w, atol=1e-12)


@pytest.mark.parametrize(("w", "phase"), [([0, 1], 1), ([1, 0], -1), ([1j, 0], 1j)])
def test_householder_vector_handles_orthogonal_and_collinear_states(w, phase):
    v = np.array([1, 0])
    u, theta = householder_vector(v, w)

    assert np.exp(1j * theta) == pytest.approx(phase)
    reflected = Statevector(v).evolve(householder_circuit(u, sparse=True)).data
    np.testing.assert_allclose(reflected, phase * np.asarray(w), atol=1e-12)


@pytest.mark.parametrize(("v", "w"), [([[1, 0]], [[1, 0]]), ([1, 0], [1]), ([1, 1], [1, 0])])
def test_householder_vector_rejects_invalid_inputs(v, w):
    with pytest.raises(ValueError):
        householder_vector(v, w)


@pytest.mark.parametrize("seed", [3, 19, 42])
@pytest.mark.parametrize("nnz", [1, 4, 5])
def test_dense_and_sparse_reflections_match_exact_matrix(nnz, seed):
    v = random_sparse_state(4, nnz, seed)
    expected = np.eye(v.size) - 2 * np.outer(v, v.conj())
    dense = Operator(householder_circuit(v)).data
    sparse = Operator(householder_circuit(v, sparse=True)).data
    for matrix in (dense, sparse):
        assert np.allclose(matrix, expected, atol=1e-12, rtol=0)
        assert np.allclose(matrix @ v, -v, atol=1e-12, rtol=0)
    assert np.allclose(dense, sparse, atol=1e-12, rtol=0)


@pytest.mark.parametrize("sparse", [False, True])
@pytest.mark.parametrize("n", [1, 4])
def test_zero_basis_state_reflection_matches_h0(n, sparse):
    v = np.zeros(1 << n)
    v[0] = 1
    matrix = Operator(householder_circuit(v, sparse=sparse)).data
    assert np.allclose(matrix, Operator(h0_circuit(n)).data, atol=1e-12, rtol=0)


@pytest.mark.parametrize("sparse", [False, True])
@pytest.mark.parametrize("nnz", [1, 4, 5])
@pytest.mark.parametrize("seed", [3, 19, 42])
def test_nearly_equal_vectors_map_with_equation_two_phase(nnz, seed, sparse):
    v = random_sparse_state(4, nnz, seed)
    perturbation = 1j * np.arange(1, v.size + 1) * v
    w = v + 1e-12 * perturbation
    w /= np.linalg.norm(w)

    u, theta = householder_vector(v, w)
    assert np.linalg.norm(u) == pytest.approx(1)
    assert theta == pytest.approx(np.pi - np.angle(np.vdot(v, w)), abs=1e-14)
    matrix = Operator(householder_circuit(u, sparse=sparse)).data
    expected = np.eye(u.size) - 2 * np.outer(u, u.conj())
    assert np.allclose(matrix, expected, atol=1e-12, rtol=0)
    assert np.allclose(matrix @ v, np.exp(1j * theta) * w, atol=1e-12, rtol=0)
