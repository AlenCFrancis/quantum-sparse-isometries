"""Run the Figure 4 style sparse state-preparation benchmark locally."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np

from .gates import dense_state_prep
from .sparse_state_prep import sparse_state_prep
from .utils import count_cnots, fidelity, random_sparse_state


def check_fidelity(circuit, state, context: str) -> None:
    """Abort the benchmark if state preparation misses its target."""
    measured = fidelity(circuit, state)
    if not measured >= 1 - 1e-9:
        raise AssertionError(f"{context}: fidelity {measured:.17g} is below {1 - 1e-9}")


def run_benchmark(
    trials: int, seed: int, *, verify_fidelity: bool = False
) -> tuple[dict[int, int], list[dict]]:
    """Measure dense baselines and sparse mean counts with standard errors."""
    if trials < 2:
        raise ValueError("At least two trials are needed to estimate standard error")

    rng = np.random.default_rng(seed)
    dense_counts = {}
    rows = []
    for n in range(3, 11):
        dense_seed = int(rng.integers(2**32))
        dense = random_sparse_state(n, 1 << n, dense_seed)
        dense_circuit = dense_state_prep(dense)
        if verify_fidelity:
            check_fidelity(dense_circuit, dense, f"Dense baseline n={n}, state seed={dense_seed}")
        dense_counts[n] = count_cnots(dense_circuit)
        for s in range(1, min(n, 4) + 1):
            counts = []
            fidelity_checked = 0
            for trial in range(1, trials + 1):
                state_seed = int(rng.integers(2**32))
                state = random_sparse_state(n, 1 << s, state_seed)
                circuit = sparse_state_prep(state)
                if verify_fidelity:
                    check_fidelity(
                        circuit, state,
                        f"Sparse n={n}, s={s}, trial={trial}, state seed={state_seed}",
                    )
                    fidelity_checked += 1
                counts.append(count_cnots(circuit))
            rows.append({
                "n": n,
                "s": s,
                "nnz": 1 << s,
                "trials": trials,
                "mean_cx": float(np.mean(counts)),
                "standard_error_cx": float(np.std(counts, ddof=1) / np.sqrt(trials)),
                "dense_cx": dense_counts[n],
                "paper_reference_cx": (n + 6 * s - 7 + 23 / 24) * (1 << s),
            })
            if verify_fidelity:
                rows[-1]["fidelity_checked"] = fidelity_checked
        print(f"Finished n={n}, dense baseline {dense_counts[n]} CNOTs", flush=True)
    return dense_counts, rows


def verified_csv_rows(dense_counts: dict[int, int], rows: list[dict]) -> list[dict]:
    """Report each sparse point and the single dense baseline for each width."""
    measurements = [
        {
            "n": n, "s": "", "method": "dense", "trials": 1,
            "mean_cnots": count, "std_error": "", "fidelity_checked": 1,
        }
        for n, count in dense_counts.items()
    ]
    measurements.extend(
        {
            "n": row["n"], "s": row["s"], "method": "sparse", "trials": row["trials"],
            "mean_cnots": row["mean_cx"], "std_error": row["standard_error_cx"],
            "fidelity_checked": row["fidelity_checked"],
        }
        for row in rows
    )
    return measurements


def save_results(
    dense_counts: dict[int, int], rows: list[dict], output_dir: Path, seed: int
) -> None:
    """Write benchmark data and a log-scale plot with standard-error bars."""
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_rows = verified_csv_rows(dense_counts, rows) if "fidelity_checked" in rows[0] else rows
    with (output_dir / "cnots.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(csv_rows[0]))
        writer.writeheader()
        writer.writerows(csv_rows)

    fig, ax = plt.subplots(figsize=(9, 6))
    ax.plot(list(dense_counts), list(dense_counts.values()), "k-s", label="Dense baseline")
    for s in range(1, 5):
        series = [row for row in rows if row["s"] == s]
        n = [row["n"] for row in series]
        points = ax.errorbar(
            n,
            [row["mean_cx"] for row in series],
            yerr=[row["standard_error_cx"] for row in series],
            fmt="o-",
            capsize=3,
            label=f"Sparse, s = {s}",
        )
        ax.plot(n, [row["paper_reference_cx"] for row in series], "--",
                color=points.lines[0].get_color(), alpha=0.65)
    ax.set(
        title="CNOT cost of sparse state preparation",
        xlabel="Number of qubits",
        ylabel="CNOT count",
        yscale="log",
        xticks=list(dense_counts),
    )
    ax.grid(axis="y", which="major", alpha=0.25)
    ax.legend()
    fig.text(
        0.5, 0.02,
        f"{rows[0]['trials']} trials per sparse point, seed {seed}. Error bars show one standard error.\n"
        "Dashed lines show the paper's reference formula with its decomposition assumptions.",
        ha="center", fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(output_dir / "cnots.png", dpi=180)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output-dir", type=Path, default=Path("benchmark_results"))
    parser.add_argument(
        "--verify-fidelity", action="store_true",
        help="check every trial and write the CSV with method and fidelity counts",
    )
    args = parser.parse_args()
    if args.trials < 2:
        parser.error("--trials must be at least 2")
    if args.verify_fidelity:
        try:
            dense_counts, rows = run_benchmark(args.trials, args.seed, verify_fidelity=True)
        except AssertionError as error:
            parser.exit(1, f"Benchmark stopped: {error}\n")
    else:
        dense_counts, rows = run_benchmark(args.trials, args.seed)
    save_results(dense_counts, rows, args.output_dir, args.seed)


if __name__ == "__main__":
    main()
