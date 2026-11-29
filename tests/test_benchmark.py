import csv
import sys

import pytest

from src import benchmark


def test_run_benchmark_aggregates_trials(monkeypatch):
    counts = iter(count for _ in range(32) for count in [2, 4])
    monkeypatch.setattr(benchmark, "dense_state_prep", lambda state: None)
    monkeypatch.setattr(benchmark, "sparse_state_prep", lambda state: state)
    monkeypatch.setattr(benchmark, "count_cnots", lambda circuit: 7 if circuit is None else next(counts))

    dense, rows = benchmark.run_benchmark(trials=2, seed=12)

    assert dense == dict.fromkeys(range(3, 11), 7)
    assert [(row["n"], row["s"]) for row in rows] == [
        (n, s) for n in range(3, 11) for s in range(1, min(n, 4) + 1)
    ]
    assert all(row["mean_cx"] == 3 and row["standard_error_cx"] == pytest.approx(1) for row in rows)


def test_main_writes_benchmark_data_and_plot(tmp_path, monkeypatch):
    rows = [{
        "n": 4,
        "s": s,
        "trials": 2,
        "mean_cx": 3,
        "standard_error_cx": 1,
        "paper_reference_cx": 5,
    } for s in range(1, 5)]

    def run(trials, seed):
        assert (trials, seed) == (2, 12)
        return {4: 7}, rows

    monkeypatch.setattr(benchmark, "run_benchmark", run)
    monkeypatch.setattr(sys, "argv", ["benchmark", "--trials", "2", "--seed", "12", "--output-dir", str(tmp_path)])
    benchmark.main()

    with (tmp_path / "cnots.csv").open(newline="", encoding="utf-8") as file:
        assert list(csv.DictReader(file)) == [
            {key: str(value) for key, value in row.items()} for row in rows
        ]
    assert (tmp_path / "cnots.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
