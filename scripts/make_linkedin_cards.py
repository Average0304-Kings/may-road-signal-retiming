"""Make plain-English LinkedIn carousel cards (1080 x 1350 px, 4:5) from results\\runs.csv.

Run:   python scripts\\make_linkedin_cards.py
Needs: pip install pandas matplotlib
Out:   results\\linkedin\\card_1.png ... card_6.png  and  results\\linkedin\\carousel.pdf
       (upload the PDF as a LinkedIn "document" post to get a swipeable carousel)
All numbers come from runs.csv, so rerun this after you rerun run_scenarios.py.
"""
import textwrap
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "linkedin"
OUT.mkdir(parents=True, exist_ok=True)
df = pd.read_csv(ROOT / "results" / "runs.csv")

INK, MUTED, GRID = "#191919", "#5c5c5c", "#e6e6e6"
GREY, BLUE, ORANGE, SOFTBLUE = "#9c9c9c", "#257de0", "#f47230", "#e8f1fc"
N_CARDS = 6
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK})

def m(option, scale, col):
    return df[(df.option == option) & (df.scale == scale)][col].mean()

def diff(option, scale, col):
    a = df[(df.option == option) & (df.scale == scale)].set_index("seed")[col]
    b = df[(df.option == "baseline") & (df.scale == scale)].set_index("seed")[col]
    return (a - b).mean()

def card(n, title=None, sub=None):
    fig = plt.figure(figsize=(6, 7.5), dpi=180)
    fig.patch.set_facecolor("white")
    if title:
        fig.text(0.07, 0.945, textwrap.fill(title, 24), fontsize=24, fontweight="bold", va="top", linespacing=1.15)
    if sub:
        fig.text(0.07, 0.80, textwrap.fill(sub, 46), fontsize=13, color=MUTED, va="top")
    fig.text(0.07, 0.03, "Mt Roskill signal study | SUMO simulation", fontsize=8.5, color=MUTED)
    fig.text(0.93, 0.03, f"{n}/{N_CARDS}", fontsize=8.5, color=MUTED, ha="right")
    return fig

def finish(fig, n, pdf):
    fig.savefig(OUT / f"card_{n}.png"); pdf.savefig(fig); plt.close(fig)

b1, b15, b2 = (m("baseline", s, "SW_right_wait") for s in (1.0, 1.5, 2.0))
a1, a15, a2 = (m("arrow_adaptive", s, "SW_right_wait") for s in (1.0, 1.5, 2.0))
cut15 = round((b15 - a15) / b15 * 100)

with PdfPages(OUT / "carousel.pdf") as pdf:
    # ---- 1. Cover ----
    fig = card(1, "Why is the right turn from May Rd into Denbigh Ave such a long wait?")
    fig.text(0.07, 0.70, "I built a traffic simulation of the\nintersection to test five ways to fix it.",
             fontsize=14, color=MUTED, va="top")
    fig.text(0.07, 0.50, f"{b1:.0f} s  \u2192  {b15:.0f} s", fontsize=44, fontweight="bold", color=ORANGE, va="top")
    fig.text(0.07, 0.385, "average wait to turn right:\nquiet afternoon \u2192 50% busier", fontsize=14, color=INK, va="top")
    fig.text(0.07, 0.16, "Swipe to see what worked  \u2192", fontsize=15, fontweight="bold", color=BLUE)
    finish(fig, 1, pdf)

    # ---- 2. The problem (diagram) ----
    fig = card(2, "The problem: a short turning lane")
    ax = fig.add_axes([0.07, 0.10, 0.86, 0.66]); ax.set_xlim(0, 8.6); ax.set_ylim(0, 10.6); ax.axis("off")
    top, bay = 9.0, 6.0                               # stop line y, bay length in car slots (39 m)
    ax.add_patch(Rectangle((0.0, 0.0), 2.0, top, color="#efefef"))            # left lane + through lane
    ax.add_patch(Rectangle((2.0, top - bay), 1.0, bay, color="#efefef"))      # right-turn bay
    ax.add_patch(Rectangle((2.0, 0.0), 1.0, top - bay, color="#c9c9c9"))      # raised median beside upstream road
    for x in (1.0, 2.0):
        ax.plot([x, x], [0, top], color="white", lw=2, ls=(0, (4, 3)))
    ax.plot([0, 3.0], [top, top], color="#d33", lw=4)                          # stop line
    ax.text(3.15, top + 0.05, "Stop line (red light)", fontsize=11, va="center", color="#b22")
    def car(x, y, color):
        ax.add_patch(FancyBboxPatch((x - 0.30, y - 0.38), 0.6, 0.76, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    fc=color, ec="white", lw=1))
    for i in range(6): car(2.5, top - 0.6 - i * 1.0, ORANGE)                  # six right-turners in the bay
    car(1.5, top - 0.6, GREY); car(1.5, top - 1.6, GREY)                       # through cars at the red light
    car(1.5, 2.6, ORANGE); car(1.5, 1.6, ORANGE); car(1.5, 0.6, GREY)          # spillover + a blocked through car
    ax.annotate("", xy=(3.45, top - bay), xytext=(3.45, top), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.3))
    ax.text(3.65, top - bay / 2, "Turning lane holds\nabout 6 cars", fontsize=12.5, fontweight="bold", va="center")
    ax.text(3.65, 3.2, "Raised median:\nthe lane can't be\nmade longer", fontsize=11.5, color=MUTED, va="center")
    ax.annotate("", xy=(1.9, 2.1), xytext=(3.55, 1.5), arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.6))
    ax.text(3.65, 1.5, "Car 7 and 8 can't fit.\nThey wait in the through\nlane and block everyone\nbehind them.",
            fontsize=12, color=ORANGE, fontweight="bold", va="center")
    ax.text(0.5, -0.65, "Left", fontsize=10, ha="center", color=MUTED)
    ax.text(1.5, -0.65, "Straight", fontsize=10, ha="center", color=MUTED)
    ax.text(2.5, -0.65, "Right", fontsize=10, ha="center", color=MUTED)
    ax.text(0.0, 10.2, "Orange = cars waiting to turn right.   Diagram, not to scale.", fontsize=9.5, color=MUTED)
    finish(fig, 2, pdf)

    # ---- 3. Chart: wait for a right-turner ----
    fig = card(3, "How long does a right-turner wait?", "Average wait in my simulation, in seconds")
    ax = fig.add_axes([0.10, 0.25, 0.84, 0.47])
    groups = ["Quiet afternoon\n(like my video)", "50% busier", "Twice as busy"]
    base, smart = [b1, b15, b2], [a1, a15, a2]
    x = np.arange(3); w = 0.36
    ax.bar(x - w / 2 - 0.01, base, w, color=GREY, label="Today's signal timings", edgecolor="white", linewidth=2)
    ax.bar(x + w / 2 + 0.01, smart, w, color=BLUE, label="With a smart arrow", edgecolor="white", linewidth=2)
    for xs, vals in ((x - w / 2 - 0.01, base), (x + w / 2 + 0.01, smart)):
        for xx, v in zip(xs, vals): ax.text(xx, v + 1.5, f"{v:.0f}", ha="center", fontsize=15, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(groups, fontsize=11.5)
    ax.set_yticks([]); ax.set_ylim(0, max(base) * 1.18)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID); ax.tick_params(length=0)
    ax.legend(loc="upper left", frameon=False, fontsize=11.5, bbox_to_anchor=(0.0, 1.08))
    fig.text(0.07, 0.15, textwrap.fill(f"When it's busy, the smart arrow cuts the wait by about {cut15}%.", 36), fontsize=15, fontweight="bold", color=BLUE, va="top", linespacing=1.25)
    finish(fig, 3, pdf)

    # ---- 4. Chart: the catch ----
    fig = card(4, "Who else is affected?", "Change in average wait at busy times (50% busier), with the smart arrow")
    ax = fig.add_axes([0.07, 0.26, 0.86, 0.46])
    rows = [("SW_right", "Cars turning right (the problem)"), ("SW_straight", "Same road, going straight"),
            ("SW_left", "Cars turning left"), ("NE_straight", "Cars coming the other way, going straight")]
    vals = [diff("arrow_adaptive", 1.5, k + "_wait") for k, _ in rows]
    y = np.arange(len(rows))[::-1] * 1.0
    for yy, v, (_, lab) in zip(y, vals, rows):
        ax.barh(yy, v, 0.42, color=BLUE if v < -1 else (ORANGE if v > 1 else GREY), edgecolor="white")
        ax.text(-56, yy + 0.42, lab, fontsize=11.5, va="bottom", ha="left", zorder=5, bbox=dict(fc="white", ec="none", pad=1.5))
        txt = "no real change" if abs(v) <= 1 else (f"{abs(v):.0f} s shorter" if v < 0 else f"{v:.0f} s longer")
        if abs(v) <= 1: ax.text(1.5, yy, txt, va="center", ha="left", fontsize=13, fontweight="bold")
        elif v < 0: ax.text(v - 1.5, yy, txt, va="center", ha="right", fontsize=13, fontweight="bold")
        else: ax.text(v + 1.5, yy, txt, va="center", ha="left", fontsize=13, fontweight="bold")
    ax.axvline(0, color=INK, lw=1.2, zorder=1)
    ax.set_xlim(-56, 52); ax.set_ylim(-0.5, 3.95); ax.set_xticks([]); ax.set_yticks([]); ax.tick_params(length=0)
    for sp in ("top", "right", "bottom", "left"): ax.spines[sp].set_visible(False)
    fig.text(0.07, 0.20, textwrap.fill("Nobody else waits longer in my model.", 40), fontsize=13.5, fontweight="bold", va="top")
    fig.text(0.07, 0.135, textwrap.fill("Right-turners from the other side share the arrow in my model. "
             "The side streets aren't in it yet, and the far-side lanes are simplified.", 66), fontsize=9.5, color=MUTED, va="top")
    finish(fig, 4, pdf)

    # ---- 5. Five ideas ----
    fig = card(5, "I tested five ideas")
    plus8_rt = -diff("arrow_plus8", 1.0, "SW_right_wait")
    others = [diff("arrow_plus8", 1.0, k + "_wait") for k in ("SW_straight", "SW_left", "NE_straight")]
    swap_rt = -diff("arrow_swap8", 1.0, "SW_right_wait"); swap_opp = diff("arrow_swap8", 1.0, "NE_straight_wait")
    first_rt = diff("arrow_first", 1.0, "SW_right_wait")
    items = [
        ("Today's timings", "The starting point.", GREY, False),
        ("Longer arrow, fixed", f"Right turn about {plus8_rt:.0f} s faster when quiet, but everyone else waits "
         f"{min(others):.0f}-{max(others):.0f} s longer, all day.", ORANGE, False),
        ("Longer arrow, taken from\nthrough traffic", f"Best for right turns ({swap_rt:.0f} s faster), but cars coming the "
         f"other way wait {swap_opp:.0f} s longer, even when quiet.", ORANGE, False),
        ("Arrow before through\ntraffic", "No help for right turns. Straight traffic waits a little less.", GREY, False),
        ("Smart arrow  (my pick)", f"Stretches (up to 30 s) only while cars are waiting. No change when quiet, about {cut15}% shorter wait when busy.", BLUE, True),
    ]
    ax = fig.add_axes([0.05, 0.08, 0.90, 0.78]); ax.set_xlim(0, 1); ax.set_ylim(0, 5); ax.axis("off")
    for i, (name, desc, col, hi) in enumerate(items):
        yy = 4 - i
        name = name.replace("\n", " ")
        if hi: ax.add_patch(FancyBboxPatch((0.0, yy + 0.04), 1.0, 0.92, boxstyle="round,pad=0.0,rounding_size=0.04", fc=SOFTBLUE, ec=BLUE, lw=1.5))
        ax.add_patch(plt.Circle((0.05, yy + 0.70), 0.018, color=col))
        ax.text(0.10, yy + 0.70, name, fontsize=13, fontweight="bold", va="center")
        ax.text(0.10, yy + 0.40, textwrap.fill(desc, 56), fontsize=10.5, va="center", color=INK, linespacing=1.25)
    finish(fig, 5, pdf)

    # ---- 6. Recommendation and limits ----
    fig = card(6, "What I'd recommend")
    fig.text(0.07, 0.80, textwrap.fill("A smart right-turn arrow: it helps when traffic is heavy and changes "
             "nothing when it's quiet.", 38), fontsize=16, fontweight="bold", color=BLUE, va="top", linespacing=1.25)
    fig.text(0.07, 0.56, "The honest bits", fontsize=15, fontweight="bold", va="top")
    bullets = ["Based on a 5-minute hand count from one video (a school-holiday afternoon)",
               "\"Busier\" means my video scaled up. It isn't measured.",
               "Side streets aren't in the model yet, and the far-side lanes are simplified",
               "Real signals are more complex than a simulation"]
    block = "\n".join(textwrap.fill(b, 46, initial_indent="\u2022  ", subsequent_indent="    ") for b in bullets)
    fig.text(0.07, 0.505, block, fontsize=12, va="top", linespacing=1.55)
    fig.text(0.07, 0.185, "Built with SUMO, a free open-source traffic simulator.\nCode and method are on my GitHub.",
             fontsize=10.5, color=MUTED, va="top")
    fig.text(0.07, 0.095, "Work in transport? I'd love your thoughts.", fontsize=13, fontweight="bold", color=BLUE)
    finish(fig, 6, pdf)
print("Saved cards and carousel.pdf to", OUT)
