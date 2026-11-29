"""Build the screening report from the project root or any working directory."""

import argparse
import csv
from pathlib import Path
from textwrap import fill

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
INK = "#172637"
TEAL = "#14665f"
MUTED = "#4c6071"
TITLE = "Sparse state preparation and Householder reflections"
matplotlib.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans"})


class Page:
    """Lay out report material from top to bottom on one A4 page."""

    def __init__(self, number, label):
        self.figure = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        self.y = 0.899
        self.text(0.095, 0.950, "BLOQ QUANTUM  /  INTERNSHIP SCREENING", 9, TEAL, "bold")
        self.rule(0.930)
        self.rule(0.071)
        self.text(0.095, 0.054, label, 8.5, MUTED)
        self.text(0.885, 0.054, str(number), 9, TEAL, "bold")

    def text(self, x, y, value, size, color=INK, weight="normal"):
        return self.figure.text(x, y, value, fontsize=size, color=color,
                                weight=weight, va="top", linespacing=1.36)

    def rule(self, y):
        self.figure.add_artist(plt.Line2D([0.095, 0.905], [y, y],
                                         transform=self.figure.transFigure, color="#a5b8bc", lw=0.7))

    def heading(self, value, major=False):
        self.text(0.095, self.y, value, 23 if major else 14, TEAL, "bold")
        self.y -= 0.047 if major else 0.032

    def para(self, value, small=False):
        lines = fill(value, width=99 if small else 86,
                     break_long_words=False, break_on_hyphens=False)
        self.text(0.095, self.y, lines, 9.3 if small else 11,
                  MUTED if small else INK)
        self.y -= (0.0156 if small else 0.0183) * (lines.count("\n") + 1) + 0.009

    def equation(self, value):
        self.text(0.125, self.y, value, 13)
        self.y -= 0.057 if "\\frac" in value else 0.043

    def table(self, headings, rows, widths):
        for index, row in enumerate([headings, *rows]):
            face = "#e3efed" if index == 0 else ("#f3f6f7" if index % 2 else "white")
            self.figure.add_artist(Rectangle((0.095, self.y - 0.028), 0.81, 0.028,
                                             transform=self.figure.transFigure, color=face, lw=0))
            x = 0.105
            for value, width in zip(row, widths, strict=True):
                self.text(x, self.y - 0.008, str(value), 9.5, INK,
                          "bold" if index == 0 else "normal")
                x += width
            self.y -= 0.028
        self.y -= 0.012

    def plot(self, path):
        height = 0.403
        axes = self.figure.add_axes([0.084, self.y - height, 0.832, height])
        axes.imshow(plt.imread(path))
        axes.axis("off")
        self.y -= height + 0.010

    def save(self, pdf):
        if self.y < 0.080:
            raise ValueError(f"Report content overlaps the footer (position {self.y:.3f})")
        pdf.savefig(self.figure, dpi=240)
        plt.close(self.figure)


def read_csv(name):
    with (ROOT / "results" / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def build(date):
    prep = read_csv("cnots.csv")
    dense = {int(r["n"]): int(r["mean_cnots"]) for r in prep if r["method"] == "dense"}
    sparse = {(int(r["n"]), int(r["s"])): float(r["mean_cnots"])
              for r in prep if r["method"] == "sparse"}
    widths = {s: [n for n in sorted(dense) if (n, s) in sparse and sparse[n, s] < dense[n]]
              for s in sorted({s for _, s in sparse})}
    hh = read_csv("householder_cnots_arbitrary_input.csv")
    cheaper = sum(int(r["sparse_cnots"]) < int(r["dense_cnots"]) for r in hh)
    examples = []
    for n, s in [(4, 3), (5, 4), (6, 4), (7, 3), (9, 4), (10, 1)]:
        examples.append((n, s, f"{sparse[n, s]:g}", f"{dense[n]:,}"))
    hh_examples = []
    for n, s, seed in [(6, 3, 19), (7, 3, 19), (10, 1, 42)]:
        row = next(r for r in hh if (int(r["n"]), int(r["s"]), int(r["seed"])) == (n, s, seed))
        hh_examples.append((n, s, seed, f"{int(row['dense_cnots']):,}", row["sparse_cnots"]))
    rerun = ROOT / "benchmark_final_check" / "cnots.csv"
    reproduced = rerun.exists() and rerun.read_bytes() == (ROOT / "results/cnots.csv").read_bytes()

    with PdfPages(HERE / "report.pdf", metadata={"Title": TITLE, "Author": "[Your Name]"}) as pdf:
        p = Page(1, "Scope and sparse preparation")
        p.text(0.095, p.y, "Sparse state preparation\nand Householder reflections", 28, INK, "bold")
        p.y -= 0.105
        p.para(f"[Your Name]  |  {date}", small=True)
        p.heading("Abstract")
        p.para("This report reproduces the sparse preparation and standard Householder constructions "
               "of Malvetti, Iten and Colbeck using different gate synthesis choices. Pivoting "
               "packs the occupied amplitudes into one block so that dense preparation can run on "
               "a smaller register. Local measurements show that the CNOT benefit depends on "
               "both width and sparsity. The reflection comparison separately compiles for "
               "arbitrary inputs, where the zero-state phase flip can account for much of the cost.")
        p.heading("Introduction")
        p.para("State preparation maps the all-zero register to a normalized vector using CNOT "
               "and single-qubit gates. The goal is to reduce the two-qubit CNOT count. Packing "
               "nonzero amplitudes together lets dense preparation act on fewer qubits. This "
               "study covers Sections 2 and 3 of the 2021 Quantum paper (5, 412) [1].")
        p.heading("Method | Section 2")
        p.para("The support is the set of indices with nonzero amplitude. Its size is nnz. The low "
               "s qubits are the row register and the remaining n minus s qubits identify a block. "
               "The ceiling gives the smallest row register with enough slots for the support.")
        p.equation(r"$s=\lceil\log_2(\mathrm{nnz})\rceil,\qquad \mathrm{block\ size}=2^s.$")
        p.para("Algorithm 1 aligns an occupied entry outside the target block with a free slot using "
               "controlled flips. A row-controlled X then swaps the aligned entry into the target. "
               "Each gate permutes every basis index that meets its conditions.")
        p.para("For the three-qubit support {000, 011, 101, 110}, s is 2 and the tied blocks select "
               "block 0. Each row below uses a two-control X on q2 with controls in order (q1, q0).")
        p.table(("Step", "Control bits", "Move", "Support after the gate"),
                [(1, "0, 1", "101 to 001", "{000, 001, 011, 110}"),
                 (2, "1, 0", "110 to 010", "{000, 001, 010, 011}")],
                [0.10, 0.17, 0.19, 0.35])
        p.para("This example needs no alignment CNOTs. Set the target block bits, prepare the "
               "compact row state, then reverse the pivot gates. Eq. (1) applies with the "
               "diagonal correction set to identity.")
        p.save(pdf)

        p = Page(2, "Householder method and implementation")
        p.heading("Method | Section 3", major=True)
        p.para("A standard Householder reflection flips the component along a normalized vector v "
               "and preserves orthogonal components. Lemma 8 expresses it as:")
        p.equation(r"$H_v=I-2|v\rangle\langle v|=\mathrm{SP}_v H_0\mathrm{SP}_v^\dagger.$")
        p.para("The rightmost operation acts first. Inverse preparation takes the v direction to "
               "the zero basis state. The middle operation flips that state's sign and preparation "
               "returns to the original basis. Both dense and sparse preparation can be used.")
        p.para("For Lemma 9, apply X to every qubit, use a multi-controlled Z on the last qubit "
               "conditioned on the other qubits being one, then apply X to every qubit again. "
               "Hadamards around the target of an MCX implement that controlled Z. With one qubit, "
               "the sequence reduces to XZX, which equals minus Z, with diagonal entries -1 and 1.")
        p.para("Equation (2) constructs a reflection taking unit v to w up to a known phase. Let "
               "a be the inner product of v and w. Choose theta as pi minus the argument of a, "
               "or zero when a is zero. Normalize the phased difference to get u.")
        p.equation(r"$|u\rangle=\frac{|v\rangle-e^{i\theta}|w\rangle}"
                   r"{\Vert |v\rangle-e^{i\theta}|w\rangle\Vert},"
                   r"\qquad H_u|v\rangle=e^{i\theta}|w\rangle.$")
        p.para("This choice makes the phased overlap real and nonpositive, so the squared norm "
               "of the difference is twice one plus the modulus of the overlap. The formula "
               "remains well defined when the inputs coincide.")
        p.heading("Implementation")
        p.para("Qiskit is little-endian. Qubit 0 is the least significant bit and the index is "
               "(block << s) | row. Pivoting selects the most occupied block, breaks ties by "
               "lowest block index, and chooses the lowest available source and destination. "
               "The classical gate records track all occupied indices through each permutation.")
        p.table(("Module in src/", "Role"),
                [("conventions.py", "Converts basis indices and Qiskit-ordered bits."),
                 ("pivoting.py", "Finds the target block and records the controlled flips."),
                 ("gates.py", "Emits controlled flips and wraps unitary dense preparation."),
                 ("sparse_state_prep.py", "Builds the compact row state and reverses the pivot."),
                 ("householder.py", "Builds reflections and the phased mapping direction."),
                 ("utils.py", "Generates inputs, checks fidelity and counts CNOTs."),
                 ("benchmark.py", "Runs the preparation comparison and writes the CSV and plot.")],
                [0.23, 0.58])
        p.save(pdf)

        p = Page(3, "Verification and benchmark figure")
        p.heading("Verification", major=True)
        p.para("The README records 152 passing tests. They cover gate action, pivoting, complex "
               "state preparation, and benchmark checks. For small Householder circuits, the "
               "tests compare the full complex operator with the analytic reflection using "
               "numerical tolerances and preserving global phase. A fidelity-only test would "
               "miss an overall sign error.")
        p.para("The preparation benchmark checks squared statevector overlap before counting "
               "CNOTs. The CSV records 6,200 successful sparse checks and 8 dense checks.")
        if reproduced:
            p.para("The saved verification rerun CSV in benchmark_final_check is byte-for-byte "
                   "identical to the published results CSV, as confirmed by a file comparison "
                   "during report preparation.")
        else:
            p.para("The saved results CSV establishes the counts and checks reported here. A "
                   "separate identical rerun CSV was unavailable at build time.")
        p.heading("State-preparation benchmark")
        p.plot(ROOT / "results/cnots.png")
        p.para("Figure 1. Supplied Figure 4 style plot. Each sparse point uses 200 trials with "
               "seed 2026 and shows one standard error. Each width has one fully populated dense "
               "baseline. The dashed lines are the paper-based reference curves.", small=True)
        p.save(pdf)

        p = Page(4, "Measured results")
        p.heading("Results", major=True)
        p.para("Both paths were transpiled locally to cx and u at optimization level 0.")
        p.table(("Qubits n", "Row width s", "Sparse mean CNOTs", "Dense CNOTs"), examples,
                [0.16, 0.18, 0.25, 0.22])
        ranges = ", ".join(f"s={s}: n={values[0]}-{values[-1]}" for s, values in widths.items())
        p.para(f"Strict crossovers computed for this report from cnots.csv are {ranges}. "
               "Each range lists all sampled widths where the sparse mean is lower than the "
               "dense baseline. Equal counts are excluded and the ranges apply to this sweep.")
        p.heading("Arbitrary-input Householder comparison")
        p.para(f"With three seeds per point, sparse synthesis was cheaper in {cheaper} of {len(hh)} "
               "paired rows, computed from the arbitrary-input CSV. For two or four nonzeros "
               "it was cheaper at every sampled width. With eight nonzeros it was cheaper at "
               "every sampled width from 7 through 10, across all three seeds.")
        p.table(("Qubits n", "Row width s", "Seed", "Dense CNOTs", "Sparse CNOTs"), hh_examples,
                [0.15, 0.17, 0.13, 0.17, 0.18])
        p.para("Remark 20 notes that H0 can dominate very sparse isometries. In the 10-qubit "
               "two-nonzero example, standalone H0 costs 290 CNOTs (README), close to the "
               "sparse reflection's 298.")
        p.heading("The extra wire at n = s + 2 for s = 4")
        p.para("The saved sparse mean falls from 270.575 at n=5 to 233.65 at n=6. In the fixed "
               "zero-padded experiment, Qiskit used the added idle wire. The full preparation "
               "fell from 230 to 122 CNOTs and the isolated MCX from 36 to 18. The default "
               "isolated synthesis relied on that wire starting at zero. This agrees with "
               "Remark 4 on why spare wires matter. The s=3 benchmark means rise monotonically.")
        p.save(pdf)

        p = Page(5, "Limitations, future work and references")
        p.heading("Deviations and limitations", major=True)
        p.heading("Synthesis choices")
        p.para("Pivoting uses exact MCX rather than the phase-relaxed constructions discussed "
               "in the paper. Dense preparation uses Qiskit StatePreparation in place of "
               "Plesch-Brukner synthesis, so the dense baseline and crossovers can differ. The "
               "paper's plotted reference formula assumes clean ancillas, which start in a "
               "known state and are restored after use.")
        p.para("The implementation allocates no dedicated ancillas, although Qiskit can use "
               "idle wires. Preparation counts assume the all-zero input. The Householder "
               "counts use qubits_initially_zero=False because the reflection acts on an "
               "arbitrary input. The dense Householder path receives sparse vectors and "
               "its CNOT count can vary with the vector at a fixed width.")
        p.heading("What the measurements cover")
        p.para("The implementation fixes the qubit split and does not use the Section 5.2 "
               "split search or minimum-Hamming-distance insertion strategy. The input "
               "remains a full statevector, so its storage grows exponentially with width. "
               "The measurements count compiled gates, and the three-seed Householder "
               "sample covers only the tested inputs.")
        p.para("The documented environment is Python 3.14.6, Qiskit 2.6.2 and Qiskit Aer "
               "0.18.4. The local Python 3.12.14 test attempt stopped before collection "
               "because the dependencies were unavailable there. The README records "
               "unverified Python 3.12 compatibility and no local Python 3.11 interpreter.")
        p.heading("Future work")
        p.para("Section 4 is the next step. Begin with the dense Householder decomposition "
               "in Section 4.1 and verify the resulting isometries on small examples. Then "
               "extend to sparse isometries, where elimination strategies affect fill-in "
               "and therefore the cost of later reflections.")
        p.heading("References")
        p.para("[1] E. Malvetti, R. Iten and R. Colbeck. Quantum Circuits for Sparse "
               "Isometries. Quantum 5, 412 (2021).", small=True)
        p.para("https://quantum-journal.org/papers/q-2021-03-15-412/", small=True)
        p.para("[2] Qiskit, version 2.6.2. Local synthesis and simulation tooling, "
               "as recorded in results/environment.txt.", small=True)
        p.save(pdf)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default="29 November 2026", help="Date on the title page")
    build(parser.parse_args().date)
