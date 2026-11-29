"""Conversions between basis indices and qubit values in Qiskit order."""


def index_to_bits(i: int, n: int) -> list[int]:
    """Return the n bits of basis index i, with qubit 0 first."""
    if n < 0 or not 0 <= i < (1 << n):
        raise ValueError("Basis index must fit in the given number of qubits")
    return [(i >> qubit) & 1 for qubit in range(n)]


def bits_to_index(bits: list[int]) -> int:
    """Return the basis index for qubit values listed with qubit 0 first."""
    index = 0
    for qubit, bit in enumerate(bits):
        if bit not in (0, 1):
            raise ValueError("Qubit values must be 0 or 1")
        index += int(bit) << qubit
    return index
