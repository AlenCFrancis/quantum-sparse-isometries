import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from src.conventions import bits_to_index, index_to_bits


@pytest.mark.parametrize("index", range(8))
def test_basis_index_matches_qiskit(index):
    bits = index_to_bits(index, 3)
    circuit = QuantumCircuit(3)
    for qubit, bit in enumerate(bits):
        if bit:
            circuit.x(qubit)

    state = Statevector.from_instruction(circuit).data
    assert np.flatnonzero(state).tolist() == [index]
    assert state[index] == 1
    assert bits_to_index(bits) == index


def test_empty_bits_represent_index_zero():
    assert index_to_bits(0, 0) == []
    assert bits_to_index([]) == 0


@pytest.mark.parametrize(("index", "width"), [(-1, 3), (8, 3), (0, -1)])
def test_index_must_fit_width(index, width):
    with pytest.raises(ValueError):
        index_to_bits(index, width)


def test_nonbinary_bits_are_rejected():
    with pytest.raises(ValueError):
        bits_to_index([1, 2])
