"""Make the three README / LinkedIn charts from results\\runs.csv.

Run:   python scripts\\make_charts.py
Needs: pip install pandas matplotlib
Out:   results\\charts\\1_right_turn_wait.png, 2_who_pays.png, 3_spillback.png
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "results" / "runs.csv"
OUT = ROOT / "results" / "charts"
OUT.mkdir(parents=True, exist_ok=True)

# Fixed colour per option (never changes between charts). Same palette as the LinkedIn carousel: blue = Baseline, green = Adaptive 30s.
OPTS = ["baseline", "arrow_plus8", "arrow_swap8", "arrow_first", "arrow_adaptive", "arrow_adaptive24"]
LABEL = {"baseline": "Baseline", "arrow_plus8": "Arrow +8 s (fixed)",
         "arrow_swap8": "Arrow +8 s from through", "arrow_first": "Arrow before through",
         "arrow_adaptive": "Recommended: Adaptive 30s", "arrow_adaptive24": "Adaptive 24s"}
COLOR = {"baseline": "#4aa8ff", "arrow_adaptive": "#3ddc97", "arrow_adaptive24": "#ff7eb6", "arrow_plus8": "#ff8a3d",
         "arrow_first": "#b18cff", "arrow_swap8": "#ffd166"}
SCALE_LABEL = {1.0: "Observed demand\n(video, 3 pm)", 1.5: "+50% demand\n(peak-like)", 2.0: "+100% demand\n(stress test)"}
BG, INK, INK2, GRID = "#0d1b2e", "#f3f6fb", "#9db0c9", "#2a4666"

plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
                     "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False})

df = pd.read_csv(RUNS)
n = df["seed"].nunique()
NOTE = f"SUMO simulation, mean of {n} random seeds per bar; error bars = 95% confidence interval. Demand scaled from a 5-minute hand count."

def ci(x):
    return 1.96 * x.std(ddof=1) / np.sqrt(len(x))

def style(ax):
    ax.yaxis.grid(True, color=GRID, linewidth=1); ax.set_axisbelow(True)
    ax.tick_params(length=0)

def title(fig, head, sub):
    fig.text(0.06, 0.965, head, fontsize=14, fontweight="bold", ha="left", va="top")
    fig.text(0.06, 0.915, sub, fontsize=10.5, color=INK2, ha="left", va="top")

# ---------- Chart 1: right-turn wait by option and demand ----------
def chart1():
    scales = sorted(df["scale"].unique())
    g = df.groupby(["option", "scale"])["SW_right_wait"].agg(["mean", ci])
    fig, ax = plt.subplots(figsize=(11, 6))
    fig.subplots_adjust(top=0.78, bottom=0.24, left=0.07, right=0.98)
    w = 0.135
    for j, o in enumerate(OPTS):
        xs = np.arange(len(scales)) + (j - 2.5) * (w + 0.01)
        m = [g.loc[(o, s), "mean"] for s in scales]
        e = [g.loc[(o, s), "ci"] for s in scales]
        ax.bar(xs, m, w, color=COLOR[o], edgecolor=BG, linewidth=1.5, label=LABEL[o])
        ax.errorbar(xs, m, yerr=e, fmt="none", ecolor=INK2, elinewidth=1, capsize=2)
        if o in ("baseline", "arrow_adaptive"):
            for x, v, ee in zip(xs, m, e):
                ax.text(x, v + ee + 1.2, f"{v:.0f}", ha="center", fontsize=9, color=INK)
    ax.set_xticks(range(len(scales))); ax.set_xticklabels([SCALE_LABEL[s] for s in scales], fontsize=10)
    ax.set_ylabel("Average right-turn wait, May Rd to Denbigh Ave (seconds)")
    style(ax)
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.16), frameon=False, fontsize=9, handlelength=1.2, labelcolor=INK)
    title(fig, "Right-turn waits are shorter with a longer arrow, and the baseline gets much worse at peak",
          "Waiting time for vehicles turning right from May Rd (SW) to Denbigh Ave")
    fig.text(0.06, 0.015, NOTE, fontsize=8, color=INK2)
    fig.savefig(OUT / "1_right_turn_wait.png", dpi=200); plt.close(fig)

# ---------- Chart 2: who pays (change vs baseline, paired by seed) ----------
def chart2(scale=1.5):
    movs = [("SW_right", "Right turn\n(May Rd to Denbigh)"), ("SW_straight", "May Rd straight\n(same approach)"),
            ("SW_left", "Left turn\n(to Stoddard)"), ("NE_straight", "Opposing May Rd\nstraight (from NE)")]
    opts = [o for o in OPTS if o != "baseline"]
    base = df[(df.option == "baseline") & (df.scale == scale)].set_index("seed")
    fig, ax = plt.subplots(figsize=(11, 6))
    fig.subplots_adjust(top=0.78, bottom=0.24, left=0.07, right=0.98)
    w = 0.15
    for j, o in enumerate(opts):
        d = df[(df.option == o) & (df.scale == scale)].set_index("seed")
        xs = np.arange(len(movs)) + (j - (len(opts) - 1) / 2) * (w + 0.01)
        diff = [(d[k + "_wait"] - base[k + "_wait"]) for k, _ in movs]
        m = [x.mean() for x in diff]; e = [ci(x) for x in diff]
        ax.bar(xs, m, w, color=COLOR[o], edgecolor=BG, linewidth=1.5, label=LABEL[o])
        ax.errorbar(xs, m, yerr=e, fmt="none", ecolor=INK2, elinewidth=1, capsize=2)
    ax.axhline(0, color=INK2, linewidth=1)
    ax.set_xticks(range(len(movs))); ax.set_xticklabels([l for _, l in movs], fontsize=10)
    ax.set_ylabel("Change in average wait vs baseline (seconds)")
    ax.text(len(movs) - 0.45, ax.get_ylim()[1] * 0.92, "longer wait", ha="right", fontsize=9, color=INK2)
    ax.text(len(movs) - 0.45, ax.get_ylim()[0] * 0.92, "shorter wait", ha="right", fontsize=9, color=INK2)
    style(ax)
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.16), frameon=False, fontsize=9, handlelength=1.2, labelcolor=INK)
    title(fig, "Fixed longer arrows are paid for by the opposing traffic. Adaptive 30s adds no wait",
          f"Change in wait vs the baseline plan at +{int((scale-1)*100)}% demand (peak-like). Below zero is better.")
    fig.text(0.06, 0.015, NOTE, fontsize=8, color=INK2)
    fig.savefig(OUT / "2_who_pays.png", dpi=200); plt.close(fig)

# ---------- Chart 3: spillback, baseline vs adaptive ----------
def chart3():
    scales = sorted(df["scale"].unique())
    pair = ["baseline", "arrow_adaptive"]
    g = df.groupby(["option", "scale"])["spill_pct"].agg(["mean", ci])
    fig, ax = plt.subplots(figsize=(10, 6.4))
    fig.subplots_adjust(top=0.78, bottom=0.24, left=0.09, right=0.98)
    w = 0.3
    for j, o in enumerate(pair):
        xs = np.arange(len(scales)) + (j - 0.5) * (w + 0.02)
        m = [g.loc[(o, s), "mean"] for s in scales]; e = [g.loc[(o, s), "ci"] for s in scales]
        ax.bar(xs, m, w, color=COLOR[o], edgecolor=BG, linewidth=1.5, label=LABEL[o])
        ax.errorbar(xs, m, yerr=e, fmt="none", ecolor=INK2, elinewidth=1, capsize=2)
        for x, v, ee in zip(xs, m, e):
            ax.text(x, v + ee + 0.25, f"{v:.1f}%", ha="center", fontsize=9)
    ax.set_xticks(range(len(scales))); ax.set_xticklabels([SCALE_LABEL[s] for s in scales], fontsize=10)
    ax.set_ylabel("% of time the queue backs into the through lane")
    style(ax)
    ax.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.16), frameon=False, fontsize=9, handlelength=1.2, labelcolor=INK)
    title(fig, "Adaptive 30s cuts how often the queue blocks the through lane at peak",
          "The right-turn bay holds about 6 cars (39 m); longer queues block through traffic")
    fig.text(0.06, 0.015, NOTE, fontsize=8, color=INK2)
    fig.savefig(OUT / "3_spillback.png", dpi=200); plt.close(fig)

chart1(); chart2(); chart3()
print("Saved charts to", OUT)
