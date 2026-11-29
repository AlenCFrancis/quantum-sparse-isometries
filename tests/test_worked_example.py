import numpy as np
import pytest

from src.pivoting import ControlledFlip, pivot_support
from src.sparse_state_prep import pivot_circuit, sparse_state_prep
from src.utils import fidelity


def test_three_qubit_worked_example():
    support = {0b000, 0b011, 0b101, 0b110}
    pivot = pivot_support(support, n=3)

    assert (pivot.row_qubits, pivot.target_block) == (2, 0)
    # Controls are listed as q0, q1 here, so the patterns read low bit first.
    assert pivot.gates == (
        ControlledFlip((0, 1), (1, 0), 2),
        ControlledFlip((0, 1), (0, 1), 2),
    )
    counts = pivot_circuit(3, pivot.gates).count_ops()
    assert counts.get("ccx", 0) == 2
    assert counts.get("cx", 0) == 0

    first, second = pivot.gates
    assert first.apply(0b101) == 0b001
    after_first = {first.apply(index) for index in support}
    assert after_first == {0b000, 0b001, 0b011, 0b110}
    assert second.apply(0b110) == 0b010
    after_second = {second.apply(index) for index in after_first}
    assert after_second == pivot.support == {0b000, 0b001, 0b010, 0b011}

    rng = np.random.default_rng(2026)
    amplitudes = rng.standard_normal(4) + 1j * rng.standard_normal(4)
    state = np.zeros(8, dtype=complex)
    state[sorted(support)] = amplitudes / np.linalg.norm(amplitudes)
    assert fidelity(sparse_state_prep(state), state) == pytest.approx(1, abs=1e-12, rel=0)
