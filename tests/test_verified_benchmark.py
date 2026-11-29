import pytest

from src import benchmark


def test_verified_benchmark_counts_checks(monkeypatch):
    checks = []
    monkeypatch.setattr(benchmark, "fidelity", lambda circuit, state: checks.append(state) or 1.0)
    monkeypatch.setattr(benchmark, "count_cnots", lambda circuit: 7)

    dense, rows = benchmark.run_benchmark(trials=2, seed=2026, verify_fidelity=True)
    measurements = benchmark.verified_csv_rows(dense, rows)

    assert len(measurements) == 39
    assert len(checks) == 70
    assert all(row["trials"] == row["fidelity_checked"] for row in measurements)


def test_verified_benchmark_stops_at_first_bad_trial(monkeypatch):
    fidelities = iter([1.0, 1.0, 0.99])
    counted = []
    monkeypatch.setattr(benchmark, "fidelity", lambda circuit, state: next(fidelities))
    monkeypatch.setattr(benchmark, "count_cnots", lambda circuit: counted.append(circuit) or 7)

    with pytest.raises(AssertionError, match=r"Sparse n=3, s=1, trial=2, state seed=\d+: fidelity"):
        benchmark.run_benchmark(trials=2, seed=2026, verify_fidelity=True)

    assert len(counted) == 2  # The dense baseline and the first sparse trial.
