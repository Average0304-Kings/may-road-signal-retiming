"""Make plain-English LinkedIn carousel cards (1080 x 1350 px, 4:5) from results\\runs.csv.

Run:   python scripts\\make_linkedin_cards.py
Needs: pip install pandas matplotlib numpy
       docs\\aerial.png  (the aerial photo used on card 2)
Out:   results\\linkedin\\card_1.png ... card_7.png  and  results\\linkedin\\carousel.pdf
       (upload the PDF as a LinkedIn "document" post to get a swipeable carousel)
All numbers come from runs.csv, so rerun this after you rerun run_scenarios.py.

Colours match the SUMO video: blue = Baseline, green = Adaptive 30s, orange = right-turners.
"""
import textwrap
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.image import imread
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "linkedin"
OUT.mkdir(parents=True, exist_ok=True)
df = pd.read_csv(ROOT / "results" / "runs.csv")

# ---- palette (dark navy + three accent colours with fixed meanings) ----
BG, PANEL, EDGE = "#0d1b2e", "#152a45", "#2a4666"
INK, MUTED = "#f3f6fb", "#9db0c9"
NEUTRAL = "#6f86a6"
BLUE, GREEN, ORANGE = "#4aa8ff", "#3ddc97", "#ff8a3d"
N_CARDS = 7
CREDIT = ""   # e.g. "Aerial imagery: <source and licence>" once you know the source
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK})
LM = 0.08     # left margin (fraction of card width)


def m(option, scale, col):
    return df[(df.option == option) & (df.scale == scale)][col].mean()


def diff(option, scale, col):
    a = df[(df.option == option) & (df.scale == scale)].set_index("seed")[col]
    b = df[(df.option == "baseline") & (df.scale == scale)].set_index("seed")[col]
    return (a - b).mean()


def panel(fig, x, y, w, h, fc=PANEL, ec=EDGE, lw=1.2):
    """Rounded panel in figure fractions (drawn behind everything else)."""
    bg = fig.axes[0]
    bg.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.035", mutation_aspect=0.8,
                                fc=fc, ec=ec, lw=lw))


def card(n, title=None, sub=None):
    fig = plt.figure(figsize=(6, 7.5), dpi=180)
    fig.patch.set_facecolor(BG)
    bgax = fig.add_axes([0, 0, 1, 1]); bgax.set_xlim(0, 1); bgax.set_ylim(0, 1); bgax.axis("off"); bgax.set_zorder(-5)
    bgax.add_patch(Rectangle((LM, 0.962), 0.035, 0.007, color=ORANGE, lw=0))          # accent bar
    fig.text(LM + 0.05, 0.9655, "MT ROSKILL SIGNAL STUDY", fontsize=7.5, color=MUTED, va="center", fontweight="bold")
    if title:
        fig.text(LM, 0.935, textwrap.fill(title, 24, break_on_hyphens=False), fontsize=24, fontweight="bold", va="top", linespacing=1.15)
    if sub:
        fig.text(LM, 0.805, textwrap.fill(sub, 46), fontsize=12.5, color=MUTED, va="top")
    fig.text(LM, 0.03, "SUMO simulation \u00b7 student project", fontsize=8, color=MUTED, va="center")
    for i in range(N_CARDS):                                                       # progress dots
        fig.text(0.92 - (N_CARDS - 1 - i) * 0.03, 0.03, "\u25cf", fontsize=7, ha="center", va="center",
                 color=ORANGE if i == n - 1 else EDGE)
    return fig


def finish(fig, n, pdf):
    fig.savefig(OUT / f"card_{n}.png", facecolor=BG)
    pdf.savefig(fig, facecolor=BG)
    plt.close(fig)


def bezier(pts, k=60):
    """Sample a chain of cubic Beziers given as 1 + 3k points."""
    pts = np.array(pts, float); out = []
    for i in range(0, len(pts) - 1, 3):
        p0, p1, p2, p3 = pts[i:i + 4]
        t = np.linspace(0, 1, k)[:, None]
        out.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)
    return np.vstack(out)


def arrow(ax, pts, color, lw=5.5, head=40, ls="-", halo="#0a1626"):
    """A clean arrow: outlined line plus a solid triangular head aligned with the path's end."""
    xy = bezier(pts) if len(pts) > 2 else np.linspace(pts[0], pts[1], 60)
    d = xy[-1] - xy[-6]; d /= np.hypot(*d); n = np.array([-d[1], d[0]])
    tip = xy[-1]; base = tip - head * d
    cut = np.hypot(*(xy - base).T).argmin()
    ax.plot(xy[:cut, 0], xy[:cut, 1], color=color, lw=lw, ls=ls, solid_capstyle="round", dash_capstyle="butt",
            path_effects=[pe.withStroke(linewidth=lw + 3.2, foreground=halo, alpha=0.9)], zorder=5)
    ax.add_patch(Polygon([tip, base + n * head * 0.36, base - n * head * 0.36], closed=True, fc=color, ec=halo,
                         lw=2.2, joinstyle="round", zorder=6))


def pill(ax, x, y, text, color=INK, dot=None, size=9.5):
    t = ax.text(x, y, ("      " if dot else "") + text, fontsize=size, fontweight="bold", color=color, va="center", ha="left",
                bbox=dict(boxstyle="round,pad=0.38,rounding_size=0.8", fc="#0a1626", ec=EDGE, lw=1, alpha=0.93), zorder=8)
    if dot:
        ax.plot([x + 9], [y], "o", ms=7, color=dot, zorder=9)
    return t


b1, b15, b2 = (m("baseline", s, "SW_right_wait") for s in (1.0, 1.5, 2.0))
a1, a15, a2 = (m("arrow_adaptive", s, "SW_right_wait") for s in (1.0, 1.5, 2.0))
cut15 = round((b15 - a15) / b15 * 100)

with PdfPages(OUT / "carousel.pdf") as pdf:
    # ---- 1. Cover ----
    fig = card(1, "Why is the right turn from May Rd into Denbigh Ave such a long wait?")
    fig.text(LM, 0.705, "I built a traffic simulation of the\nintersection to test ways to fix it.", fontsize=14, color=MUTED, va="top")
    panel(fig, LM, 0.255, 0.84, 0.33)
    fig.text(LM + 0.05, 0.545, "AVERAGE WAIT TO TURN RIGHT", fontsize=9, color=MUTED, fontweight="bold", va="top")
    fig.text(LM + 0.05, 0.495, f"{b1:.0f} s", fontsize=44, fontweight="bold", color=INK, va="top")
    fig.text(LM + 0.40, 0.495, "\u2192", fontsize=40, color=MUTED, va="top")
    fig.text(LM + 0.50, 0.495, f"{b15:.0f} s", fontsize=44, fontweight="bold", color=ORANGE, va="top")
    fig.text(LM + 0.05, 0.345, "quiet afternoon", fontsize=11, color=MUTED, va="top")
    fig.text(LM + 0.50, 0.345, "50% busier", fontsize=11, color=MUTED, va="top")
    fig.text(LM, 0.155, "Swipe to see what worked  \u2192", fontsize=14, fontweight="bold", color=GREEN, va="center")
    finish(fig, 1, pdf)

    # ---- 2. The junction (aerial photo) ----
    fig = card(2, "The junction")
    fig.text(LM, 0.866, "Mt Roskill, Auckland", fontsize=12.5, color=MUTED, va="top")
    img = imread(ROOT / "docs" / "aerial.png")[..., :3] * 0.88
    h, w = img.shape[:2]
    axw = 0.84; axh = axw * 6 / 7.5 * h / w * (7.5 / 6) * (6 / 7.5) * 1.0   # keep the photo's true aspect ratio
    axh = axw * 6 * h / w / 7.5
    ax = fig.add_axes([LM, 0.175, axw, axh])
    im = ax.imshow(img, extent=(0, w, h, 0), aspect="auto"); ax.set_xlim(0, w); ax.set_ylim(h, 0); ax.axis("off")
    clip = FancyBboxPatch((0, 0), w, h, boxstyle="round,pad=0,rounding_size=26", transform=ax.transData, fc="none", ec="none")
    ax.add_patch(clip); im.set_clip_path(clip)
    ax.add_patch(FancyBboxPatch((0, 0), w, h, boxstyle="round,pad=0,rounding_size=26", fc="none", ec=EDGE, lw=2, zorder=3))
    # oncoming May Rd traffic: down the middle (straight) lane of the NE approach, dashed and quiet
    arrow(ax, [(533, 125), (438, 262)], "#dbe7f5", lw=3.2, head=34, ls=(0, (3.2, 2.2)))
    # the right turn: from the right-hand lane at the front of the SW queue, round the corner,
    # into the kerb-side lane of Denbigh Ave (SE arm). Control points follow the lane directions.
    arrow(ax, [(272, 430), (302, 384), (401, 354), (488, 403)], ORANGE, lw=5, head=38)
    pill(ax, 36, 92, "Stoddard Rd")
    pill(ax, 440, 30, "May Rd (NE)")
    pill(ax, 28, 640, "May Rd (SW)")
    pill(ax, 535, 650, "Denbigh Ave")
    pill(ax, 215, 300, "Right turn into Denbigh Ave", color=ORANGE, dot=ORANGE, size=9)
    pill(ax, 566, 150, "Oncoming traffic", color="#dbe7f5", dot="#dbe7f5", size=9)
    fig.text(LM, 0.135, textwrap.fill("We drive on the left, so turning right means crossing the oncoming May Rd traffic.", 48),
             fontsize=11.5, va="top", linespacing=1.35)
    if CREDIT:
        fig.text(LM, 0.075, CREDIT, fontsize=7, color=MUTED, va="top")
    finish(fig, 2, pdf)

    # ---- 3. The problem (diagram) ----
    fig = card(3, "The problem: a short turning lane")
    ax = fig.add_axes([0.07, 0.10, 0.86, 0.66]); ax.set_xlim(0, 8.6); ax.set_ylim(0, 10.6); ax.axis("off")
    top, bay = 9.0, 6.0                                # stop line y, bay length in car slots (39 m)
    ROAD, MEDIAN, DASH = "#1f3a5c", "#364f6b", "#56708f"
    ax.add_patch(Rectangle((0.0, 0.0), 2.0, top, color=ROAD))                  # left lane + through lane
    ax.add_patch(Rectangle((2.0, top - bay), 1.0, bay, color=ROAD))            # right-turn bay
    ax.add_patch(Rectangle((2.0, 0.0), 1.0, top - bay, color=MEDIAN))          # raised median beside upstream road
    for x in (1.0, 2.0):
        ax.plot([x, x], [0, top], color=DASH, lw=2, ls=(0, (4, 3)))
    ax.plot([0, 3.0], [top, top], color="#ff5a5a", lw=4)                       # stop line
    ax.text(3.15, top + 0.05, "Stop line (red light)", fontsize=11, va="center", color="#ff8080")

    def car(x, y, color):
        ax.add_patch(FancyBboxPatch((x - 0.30, y - 0.38), 0.6, 0.76, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    fc=color, ec=BG, lw=1))
    for i in range(6): car(2.5, top - 0.6 - i * 1.0, ORANGE)                   # six right-turners in the bay
    car(1.5, top - 0.6, NEUTRAL); car(1.5, top - 1.6, NEUTRAL)                 # through cars at the red light
    car(1.5, 2.6, ORANGE); car(1.5, 1.6, ORANGE); car(1.5, 0.6, NEUTRAL)       # spillover + a blocked through car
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
    finish(fig, 3, pdf)

    # ---- 4. Chart: wait for a right-turner ----
    fig = card(4, "How long does a right-turner wait?", "Average wait in my simulation, in seconds")
    ax = fig.add_axes([0.10, 0.25, 0.84, 0.47]); ax.set_facecolor("none")
    groups = ["Quiet afternoon\n(like my video)", "50% busier", "Twice as busy"]
    base, smart = [b1, b15, b2], [a1, a15, a2]
    x = np.arange(3); w = 0.36
    ax.bar(x - w / 2 - 0.01, base, w, color=BLUE, label="Baseline", edgecolor=BG, linewidth=2)
    ax.bar(x + w / 2 + 0.01, smart, w, color=GREEN, label="Adaptive 30s", edgecolor=BG, linewidth=2)
    for xs, vals in ((x - w / 2 - 0.01, base), (x + w / 2 + 0.01, smart)):
        for xx, v in zip(xs, vals): ax.text(xx, v + 1.5, f"{v:.0f}", ha="center", fontsize=15, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(groups, fontsize=11.5, color=MUTED)
    ax.set_yticks([]); ax.set_ylim(0, max(base) * 1.18)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(EDGE); ax.tick_params(length=0)
    ax.legend(loc="upper left", frameon=False, fontsize=11.5, bbox_to_anchor=(0.0, 1.08), labelcolor=INK)
    fig.text(LM, 0.15, textwrap.fill(f"When it's busy, Adaptive 30s cuts the wait by about {cut15}%.", 36), fontsize=15,
             fontweight="bold", color=GREEN, va="top", linespacing=1.25)
    finish(fig, 4, pdf)

    # ---- 5. Chart: the catch ----
    fig = card(5, "Who else is affected?", "Change in average wait at busy times (50% busier), with Adaptive 30s")
    ax = fig.add_axes([0.07, 0.26, 0.86, 0.46]); ax.set_facecolor("none")
    rows = [("SW_right", "Cars turning right (the problem)"), ("SW_straight", "Same road, going straight"),
            ("SW_left", "Cars turning left"), ("NE_straight", "Cars coming the other way, going straight")]
    vals = [diff("arrow_adaptive", 1.5, k + "_wait") for k, _ in rows]
    y = np.arange(len(rows))[::-1] * 1.0
    for yy, v, (_, lab) in zip(y, vals, rows):
        ax.barh(yy, v, 0.42, color=GREEN if v < -1 else (ORANGE if v > 1 else NEUTRAL), edgecolor=BG)
        ax.text(-56, yy + 0.42, lab, fontsize=11.5, va="bottom", ha="left", zorder=5, color=MUTED, bbox=dict(fc=BG, ec="none", pad=1.5))
        txt = "no real change" if abs(v) <= 1 else (f"{abs(v):.0f} s shorter" if v < 0 else f"{v:.0f} s longer")
        if abs(v) <= 1: ax.text(1.5, yy, txt, va="center", ha="left", fontsize=13, fontweight="bold")
        elif v < 0: ax.text(v - 1.5, yy, txt, va="center", ha="right", fontsize=13, fontweight="bold")
        else: ax.text(v + 1.5, yy, txt, va="center", ha="left", fontsize=13, fontweight="bold")
    ax.axvline(0, color=MUTED, lw=1.2, zorder=1)
    ax.set_xlim(-56, 52); ax.set_ylim(-0.5, 3.95); ax.set_xticks([]); ax.set_yticks([]); ax.tick_params(length=0)
    for sp in ("top", "right", "bottom", "left"): ax.spines[sp].set_visible(False)
    fig.text(LM, 0.20, textwrap.fill("Nobody else waits longer in my model.", 40), fontsize=13.5, fontweight="bold", va="top")
    fig.text(LM, 0.135, textwrap.fill("Right-turners from the other side share the arrow in my model. "
             "The side streets aren't in it yet, and the far-side lanes are simplified.", 66), fontsize=9.5, color=MUTED, va="top")
    finish(fig, 5, pdf)

    # ---- 6. Five ideas ----
    fig = card(6, "I tested five ideas")
    plus8_rt = -diff("arrow_plus8", 1.0, "SW_right_wait")
    others = [diff("arrow_plus8", 1.0, k + "_wait") for k in ("SW_straight", "SW_left", "NE_straight")]
    swap_rt = -diff("arrow_swap8", 1.0, "SW_right_wait"); swap_opp = diff("arrow_swap8", 1.0, "NE_straight_wait")
    items = [
        ("Baseline", "Today's timings, the starting point.", BLUE, False),
        ("Longer arrow, fixed", f"Right turn about {plus8_rt:.0f} s faster when quiet, but everyone else waits "
         f"{min(others):.0f}-{max(others):.0f} s longer, all day.", ORANGE, False),
        ("Longer arrow, taken from through traffic", f"Best for right turns ({swap_rt:.0f} s faster), but cars coming the "
         f"other way wait {swap_opp:.0f} s longer, even when quiet.", ORANGE, False),
        ("Arrow before through traffic", "No help for right turns. Straight traffic waits a little less.", NEUTRAL, False),
        ("Adaptive 30s  (my pick)", f"Stretches (up to 30 s) only while cars are waiting. No change when quiet, "
         f"about {cut15}% shorter wait when busy.", GREEN, True),
    ]
    ax = fig.add_axes([0.05, 0.08, 0.90, 0.78]); ax.set_xlim(0, 1); ax.set_ylim(0, 5); ax.axis("off")
    for i, (name, desc, col, hi) in enumerate(items):
        yy = 4 - i
        ax.add_patch(FancyBboxPatch((0.0, yy + 0.05), 1.0, 0.90, boxstyle="round,pad=0.0,rounding_size=0.04",
                                    fc="#123a3a" if hi else PANEL, ec=GREEN if hi else EDGE, lw=1.8 if hi else 1.0))
        ax.add_patch(plt.Circle((0.05, yy + 0.72), 0.017, color=col))
        ax.text(0.10, yy + 0.72, name, fontsize=12.5, fontweight="bold", va="center")
        ax.text(0.10, yy + 0.38, textwrap.fill(desc, 58), fontsize=10, va="center", color=INK if hi else MUTED, linespacing=1.25)
    finish(fig, 6, pdf)

    # ---- 7. Recommendation and limits ----
    fig = card(7, "What I'd recommend")
    fig.text(LM, 0.80, textwrap.fill("Adaptive 30s, a smart right-turn arrow: it helps when traffic is heavy and changes "
             "nothing when it's quiet.", 38), fontsize=16, fontweight="bold", color=GREEN, va="top", linespacing=1.25)
    panel(fig, LM, 0.245, 0.84, 0.36)
    fig.text(LM + 0.04, 0.575, "The honest bits", fontsize=14, fontweight="bold", va="top")
    bullets = ["Based on a 5-minute hand count from one video (a school-holiday afternoon)",
               "\"Busier\" means my video scaled up. It isn't measured.",
               "Side streets aren't in the model yet, and the far-side lanes are simplified",
               "Real signals are more complex than a simulation"]
    block = "\n".join(textwrap.fill(b, 44, initial_indent="\u2022  ", subsequent_indent="    ") for b in bullets)
    fig.text(LM + 0.04, 0.525, block, fontsize=10.8, va="top", linespacing=1.5, color=INK)
    fig.text(LM, 0.195, "Built with SUMO, a free open-source traffic simulator.\nCode and method are on my GitHub.",
             fontsize=10, color=MUTED, va="top")
    fig.text(LM, 0.105, "Work in transport? I'd love your thoughts.", fontsize=13, fontweight="bold", color=ORANGE)
    finish(fig, 7, pdf)
print("Saved cards and carousel.pdf to", OUT)
