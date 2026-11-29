from itertools import combinations
from random import Random

import pytest

from src.pivoting import ControlledFlip, pivot_support


def test_controlled_flip_applies_only_to_matching_basis_indices():
    gate = ControlledFlip((1, 0), (0, 1), 2)
    assert [gate.apply(index) for index in range(8)] == [0, 5, 2, 3, 4, 1, 6, 7]


def test_three_qubit_example_matches_notes():
    result = pivot_support({0b000, 0b011, 0b101, 0b110}, n=3)

    assert result.target_block == 0
    assert result.row_qubits == 2
    assert result.support == {0, 1, 2, 3}
    assert result.gates == (
        ControlledFlip((0, 1), (1, 0), 2),
        ControlledFlip((0, 1), (0, 1), 2),
    )


def test_alignment_can_control_on_zero():
    result = pivot_support({0, 4, 5, 7}, n=3)

    assert result.target_block == 1
    assert result.support == {4, 5, 6, 7}
    assert result.gates == (
        ControlledFlip((2,), (0,), 1),
        ControlledFlip((0, 1), (0, 1), 2),
    )


def test_insertion_updates_another_occupied_index_with_the_same_row():
    result = pivot_support({0, 3, 5, 13}, n=4)

    # The first gate moves 5 to 1 and also moves 13 to 9.
    # The remaining gates must use 9 as the next source.
    assert result.gates == (
        ControlledFlip((0, 1), (1, 0), 2),
        ControlledFlip((3,), (1,), 0),
        ControlledFlip((3,), (1,), 1),
        ControlledFlip((0, 1), (0, 1), 3),
    )
    assert result.support == {0, 1, 2, 3}


@pytest.mark.parametrize(
    ("indices", "n", "target", "s"),
    [({0}, 0, 0, 0), ({6}, 3, 6, 0), (set(range(8)), 3, 0, 3), ({4, 5}, 3, 2, 1)],
)
def test_already_pivoted_support_needs_no_gates(indices, n, target, s):
    result = pivot_support(indices, n)

    assert result.target_block == target
    assert result.row_qubits == s
    assert result.support == indices
    assert result.gates == ()


def assert_pivot_invariants(indices, n):
    original = frozenset(indices)
    result = pivot_support(indices, n)
    assert indices == original
    assert len(result.support) == len(original)
    assert {index >> result.row_qubits for index in result.support} == {result.target_block}

    replayed = original
    for gate in result.gates:
        replayed = {gate.apply(index) for index in replayed}
        assert len(replayed) == len(original)
    assert replayed == result.support

    for gate in reversed(result.gates):
        replayed = {gate.apply(index) for index in replayed}
    assert replayed == original


def test_pivot_invariants_for_every_nonempty_three_qubit_support():
    for nnz in range(1, 9):
        for indices in combinations(range(8), nnz):
            assert_pivot_invariants(set(indices), n=3)


@pytest.mark.parametrize(("n", "nnz"), [(4, 3), (5, 6), (6, 17), (8, 31)])
def test_pivot_invariants_for_larger_random_supports(n, nnz):
    rng = Random(72)
    for _ in range(20):
        assert_pivot_invariants(set(rng.sample(range(1 << n), nnz)), n)


@pytest.mark.parametrize(("indices", "n"), [(set(), 3), ({-1}, 3), ({8}, 3), ({0}, -1)])
def test_invalid_support_is_rejected(indices, n):
    with pytest.raises(ValueError):
        pivot_support(indices, n)
