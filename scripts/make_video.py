"""Make a side-by-side traffic video: today's signal timings vs the smart (adaptive) right arrow.

Run:    python scripts\\make_video.py
Needs:  pip install matplotlib numpy imageio imageio-ffmpeg     (SUMO must be on your PATH)
Output: results\\video\\may_road_comparison.mp4   (1920 x 1080, landscape, same map angle as sumo-gui)

Options: --scale 1.5 (traffic level)  --seed 1  --start 1800 (sim second; a typical 3-minute window)  --length 180 (sim seconds)
         --speed 5 (playback speed)   --fps 20
Both panels use the SAME random traffic; only the signal plan differs.
"""
import argparse, math, subprocess, sys
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.patches import Polygon, Ellipse
import imageio.v2 as imageio

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_scenarios as R

ROOT = R.ROOT
OUT = ROOT / "results" / "video"
OUT.mkdir(parents=True, exist_ok=True)
TMP = OUT / "tmp"; TMP.mkdir(exist_ok=True)

ap = argparse.ArgumentParser()
ap.add_argument("--scale", type=float, default=1.5)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--start", type=int, default=1800)
ap.add_argument("--length", type=int, default=180)
ap.add_argument("--speed", type=float, default=5.0)
ap.add_argument("--fps", type=int, default=20)
args = ap.parse_args()

plt.rcParams["font.family"] = "DejaVu Sans"      # ships with matplotlib, so the layout is the same on every PC
ORANGE, GREY, BLUE, INK, MUTED = "#f47230", "#9c9c9c", "#257de0", "#191919", "#5c5c5c"
BAY_LANES = {"1121530080_2", "626290488#0_2"}
SHARED_LANES = {"616989509#0_1", "616989509#1_1"}   # upstream lane that goes straight AND right
APPROACH = ("26660484#1", "1362779264", "616989509#0", "616989509#1", "1121530080", "626290488#0")
ARROW_LINK = 16          # index of the May Rd (SW) right-turn link in the signal string
CX, CY = 392.6, 199.5    # junction centre
THETA = 0.0                        # no rotation: same angle as sumo-gui
XLIM, YLIM = (-112, 58), (-85, 30)
def Tinv(x, y): return x, y

def T(x, y):
    x, y = x - CX, y - CY
    return x * math.cos(THETA) - y * math.sin(THETA), x * math.sin(THETA) + y * math.cos(THETA)

# ---------- run SUMO for one plan ----------
def simulate(name):
    tl = TMP / f"tl_{name}.add.xml"; R.write_tl(name, R.OPTIONS[name], tl)
    st = TMP / f"states_{name}.add.xml"
    states = TMP / f"states_{name}.xml"
    st.write_text(f'<additional><timedEvent type="SaveTLSStates" source="{R.TLS}" dest="{states.as_posix()}"/></additional>')
    fcd = TMP / f"fcd_{name}.xml"
    end = args.start + args.length + 2
    cmd = ["sumo", "-n", str(R.NET), "-r", str(R.ROU), "-a", f"{R.DET},{tl},{st}", "--no-step-log", "--no-warnings",
           "-e", str(end), "--seed", str(args.seed), "--scale", str(args.scale), "--fcd-output", str(fcd)]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=str(TMP))
    if p.returncode != 0: print(p.stdout + p.stderr); sys.exit("SUMO failed. Is sumo on your PATH?")
    veh = {}                                    # time -> list of (id, x, y, angle, type, speed, lane)
    for ev, el in ET.iterparse(fcd, events=("end",)):
        if el.tag == "timestep":
            t = float(el.get("time"))
            veh[t] = [(v.get("id"), float(v.get("x")), float(v.get("y")), float(v.get("angle")), v.get("type"),
                       float(v.get("speed")), v.get("lane")) for v in el.findall("vehicle")]
            el.clear()
    arrow = {}
    for el in ET.parse(states).getroot().iter():
        if el.get("state"): arrow[float(el.get("time"))] = el.get("state")[ARROW_LINK]
    return veh, arrow

print("Running SUMO (today's timings) ..."); data = {"baseline": simulate("baseline")}
print("Running SUMO (smart arrow) ...");     data["arrow_adaptive"] = simulate("arrow_adaptive")

# ---------- read the road network ----------
root = ET.parse(R.NET).getroot()
lanes, bay, shared, polys = [], [], [], []
for e in root.findall("edge"):
    for l in e.findall("lane"):
        pts = [T(*map(float, p.split(","))) for p in l.get("shape").split()]
        w = float(l.get("width") or 3.2)
        (bay if l.get("id") in BAY_LANES or l.get("id").startswith(":10258217611_2_2") else shared if l.get("id") in SHARED_LANES else lanes).append((pts, w))
for j in root.findall("junction"):
    if j.get("shape") and not j.get("id").startswith(":"):
        polys.append([T(*map(float, p.split(","))) for p in j.get("shape").split()])

def stats(vlist, arrow_char):
    stopped = [v for v in vlist if v[0].startswith("SW_right") and v[5] < 0.5 and v[6] and not v[6].startswith(":")
               and v[6].rsplit("_", 1)[0] in APPROACH]
    in_bay = sum(1 for v in stopped if v[6] in BAY_LANES)
    return len(stopped), len(stopped) - in_bay, arrow_char

# ---------- figure ----------
W, H, DPI = 1920, 1080, 100
fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI); fig.patch.set_facecolor("white")
FW = 0.49
ppm = FW * W / (XLIM[1] - XLIM[0])                # pixels per metre in each panel
pt_per_m = ppm * 72 / DPI
AH = ppm * (YLIM[1] - YLIM[0]) / H                # axes height as a fraction of the figure
AY = 0.185
panels = {}
RENDERER = fig.canvas.get_renderer()
def fit(t, max_px, samples=None):
    """Shrink a text object's font until its widest version fits in max_px pixels."""
    txt = t.get_text()
    for sample in (samples or [txt]):
        t.set_text(sample)
        w = t.get_window_extent(RENDERER).width
        if w > max_px: t.set_fontsize(t.get_fontsize() * max_px / w * 0.97)
    t.set_text(txt)
    return t
SPEC = (("baseline", 0.0, GREY, "BASELINE", "today's timings"),
        ("arrow_adaptive", 0.5, BLUE, "RECOMMENDED", "smart arrow (max 30 s)"))
for name, x0, col, tag, title in SPEC:
    ax = fig.add_axes([x0 + 0.005, AY, FW, AH])
    ax.set_xlim(*XLIM); ax.set_ylim(*YLIM); ax.set_aspect("equal"); ax.axis("off")
    ax.add_collection(PolyCollection(polys, facecolors="#dcdcdc", edgecolors="none", zorder=1))
    ax.add_collection(LineCollection([p for p, w in lanes], colors="#dcdcdc", linewidths=[(w - 0.25) * pt_per_m for p, w in lanes], capstyle="butt", zorder=2))
    ax.add_collection(LineCollection([p for p, w in bay], colors="#bcd7f6", linewidths=[(w - 0.25) * pt_per_m for p, w in bay], capstyle="butt", zorder=3))
    ax.add_collection(LineCollection([p for p, w in shared], colors="#fbe3c8", linewidths=[(w - 0.25) * pt_per_m for p, w in shared], capstyle="butt", zorder=3))
    allb = [pt for pts, w in bay for pt in pts]
    bx, by = sum(q[0] for q in allb) / len(allb), sum(q[1] for q in allb) / len(allb)
    ax.text(bx + 9, by, "Right-turn only lane\n(fits 6-7 cars)", fontsize=14, color="#2f6db5", ha="left", va="center", zorder=9,
            bbox=dict(fc="white", ec="none", alpha=0.9, pad=2), linespacing=1.2)
    allsh = [pt for pts, w in shared for pt in pts]
    sx, sy = sum(q[0] for q in allsh) / len(allsh), sum(q[1] for q in allsh) / len(allsh)
    ax.text(sx + 10, sy, "Shared lane:\nstraight + right", fontsize=14, color="#b5651d", ha="left", va="center", zorder=9,
            bbox=dict(fc="white", ec="none", alpha=0.9, pad=2), linespacing=1.2)
    pc = PolyCollection([], zorder=6); ax.add_collection(pc)
    fig.patches.append(plt.Rectangle((x0 + 0.005, AY + AH + 0.012), FW, 0.075, transform=fig.transFigure, color=col))
    fit(fig.text(x0 + 0.005 + FW / 2, AY + AH + 0.012 + 0.0375, f"{tag}:  {title}", fontsize=30, fontweight="bold", color="white", ha="center", va="center"), FW * W * 0.94)
    t_wait = fit(fig.text(x0 + 0.02, 0.145, "", fontsize=22, fontweight="bold", color=INK, va="center"), FW * W * 0.92, ["88 cars waiting to turn right"])
    t_block = fit(fig.text(x0 + 0.02, 0.098, "", fontsize=19, color=INK, va="center"), FW * W * 0.92, ["88 stuck in the through lane"])
    t_arrow = fit(fig.text(x0 + 0.055, 0.053, "", fontsize=19, color=INK, va="center"), FW * W * 0.85, ["Right arrow: GREEN"])
    fig.patches.append(Ellipse((x0 + 0.032, 0.053), 0.0225, 0.04, transform=fig.transFigure, color=GREY))
    panels[name] = dict(pc=pc, wait=t_wait, block=t_block, arrow=t_arrow, dot=fig.patches[-1])
fit(fig.text(0.5, 0.955, "Same traffic. Same 3 minutes. Two signal plans.", fontsize=32, fontweight="bold", ha="center", va="center"), W * 0.9)
fit(fig.text(0.5, 0.905, f"Right turn from May Rd into Denbigh Ave   |   Simulated busy period (+{int((args.scale - 1) * 100)}% traffic)   |   Orange = cars turning right", fontsize=16, color=MUTED, ha="center", va="center"), W * 0.94)
clock = fit(fig.text(0.5, 0.016, "", fontsize=14, color=MUTED, ha="center", va="center"), W * 0.9, ["Time 3:00   |   SUMO simulation, 5x speed. Not real footage."])

def interp(veh, t):
    t0 = math.floor(t); f = t - t0
    a = {v[0]: v for v in veh.get(float(t0), [])}
    b = {v[0]: v for v in veh.get(float(t0 + 1), [])}
    out = []
    for vid in set(a) | set(b):
        va, vb = a.get(vid), b.get(vid)
        if va and vb:
            dang = ((vb[3] - va[3] + 180) % 360) - 180
            out.append((vid, va[1] + (vb[1] - va[1]) * f, va[2] + (vb[2] - va[2]) * f, va[3] + dang * f, vb[4]))
        else:
            v = va or vb; out.append((vid, v[1], v[2], v[3], v[4]))
    return out

def car_poly(x, y, ang, length, width):
    a = math.radians(ang); dx, dy = math.sin(a), math.cos(a)
    px, py = -dy, dx
    fx, fy, rx, ry = x, y, x - dx * length, y - dy * length
    pts = [(fx + px * width / 2, fy + py * width / 2), (fx - px * width / 2, fy - py * width / 2),
           (rx - px * width / 2, ry - py * width / 2), (rx + px * width / 2, ry + py * width / 2)]
    return [T(*p) for p in pts]

sub = 4
nframes = int(args.length * args.fps / args.speed)
writer = imageio.get_writer(str(OUT / "may_road_comparison.mp4"), fps=args.fps, codec="libx264", quality=8, macro_block_size=1)
print(f"Rendering {nframes} frames ...")
for fr in range(nframes):
    t = args.start + fr * args.speed / args.fps
    for name, (veh, arrow) in data.items():
        P = panels[name]; polys_, cols = [], []
        for vid, x, y, ang, typ in interp(veh, t):
            heavy = "truck" in (typ or "")
            polys_.append(car_poly(x, y, ang, 10.0 if heavy else 4.5, 2.1 if heavy else 1.9))
            cols.append(ORANGE if vid.startswith("SW_right") else GREY)
        P["pc"].set_verts(polys_); P["pc"].set_facecolor(cols); P["pc"].set_edgecolor("white"); P["pc"].set_linewidth(0.6)
        n, outside, ch = stats(veh.get(float(math.floor(t)), []), arrow.get(float(math.floor(t)), "r"))
        P["wait"].set_text(f"{n} cars waiting to turn right")
        P["block"].set_text(f"{outside} stuck in the through lane" if outside else "Through lane clear")
        P["block"].set_color(ORANGE if outside else MUTED); P["block"].set_fontweight("bold" if outside else "normal")
        green = ch in "Gg"; amber = ch in "yY"
        P["arrow"].set_text("Right arrow: " + ("GREEN" if green else "AMBER" if amber else "RED"))
        P["dot"].set_color("#2a9d3f" if green else "#f2a600" if amber else "#d33")
    clock.set_text(f"Time {int((t - args.start) // 60)}:{int((t - args.start) % 60):02d}   |   SUMO simulation, {args.speed:g}x speed. Not real footage.")
    fig.canvas.draw()
    writer.append_data(np.asarray(fig.canvas.buffer_rgba())[:, :, :3])
    if fr % 100 == 0: print(f"  {fr}/{nframes}")
writer.close()
print("Saved", OUT / "may_road_comparison.mp4")
