"""Classical form of Algorithm 1 for sparse state preparation."""

from collections import Counter
from collections.abc import Set
from dataclasses import dataclass

from .conventions import index_to_bits


@dataclass(frozen=True)
class ControlledFlip:
    """An X gate with controls and pattern in corresponding Qiskit index order."""

    controls: tuple[int, ...]
    pattern: tuple[int, ...]
    target: int

    def apply(self, index: int) -> int:
        """Return the basis index after this gate."""
        if all((index >> qubit) & 1 == bit for qubit, bit in zip(self.controls, self.pattern)):
            return index ^ (1 << self.target)
        return index


@dataclass(frozen=True)
class PivotResult:
    """The target block, row width, and basis permutation in execution order."""

    target_block: int
    row_qubits: int
    support: frozenset[int]
    gates: tuple[ControlledFlip, ...]


def pivot_support(indices: Set[int], n: int) -> PivotResult:
    """Move the nonzero basis indices into one block without using Qiskit."""
    if n < 0 or not indices or any(not 0 <= index < (1 << n) for index in indices):
        raise ValueError("Support must be nonempty and within the n-qubit basis")

    support = set(indices)
    s = (len(support) - 1).bit_length()
    block_counts = Counter(index >> s for index in support)
    target = min(block_counts, key=lambda block: (-block_counts[block], block))
    block_start = target << s
    block_stop = block_start + (1 << s)
    row_controls = tuple(range(s))
    gates: list[ControlledFlip] = []

    while True:
        source = min((index for index in support if index >> s != target), default=None)
        if source is None:
            break

        destination = next(index for index in range(block_start, block_stop) if index not in support)
        differences = index_to_bits(source ^ destination, n)
        control = differences.index(1, s)
        control_bit = (source >> control) & 1

        # Align all differing bits except the chosen block bit.
        for qubit, differs in enumerate(differences):
            if differs and qubit != control:
                align = ControlledFlip((control,), (control_bit,), qubit)
                support = {align.apply(index) for index in support}
                gates.append(align)

        # The aligned source and empty destination now differ only on control.
        row = destination - block_start
        insert = ControlledFlip(row_controls, tuple(index_to_bits(row, s)), control)
        support = {insert.apply(index) for index in support}
        gates.append(insert)

    return PivotResult(target, s, frozenset(support), tuple(gates))
