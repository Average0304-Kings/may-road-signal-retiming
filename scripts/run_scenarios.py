"""Run SUMO for each signal option x demand scale x seed and print a summary table.

Run from anywhere:   python scripts\\run_scenarios.py
Quick test:          python scripts\\run_scenarios.py --seeds 3
Writes:              results\\summary.csv  and  results\\runs.csv
"""
import argparse, csv, re, statistics as S, subprocess, sys, collections
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
NET = ROOT / "network" / "may-road.net.xml"
ROU = ROOT / "demand" / "baseline.rou.xml"
DET = ROOT / "network" / "detectors.add.xml"
RES = ROOT / "results"
TLS = "cluster_11287511321_11287511322_11287511324_11287511327_#1more"

# Phase states (18 links). R = rows are (duration, state).
THRU   = "rrrrrGGGrrrrrrGGrr"   # May Rd through + left, right turns red
THRU_Y = "rrrrryyyrrrrrryyrr"
ARROW  = "rrrrrrrrGGrrrrrrGG"   # May Rd right-turn arrows (both directions)
ARROW_Y= "rrrrrrrryyrrrrrryy"
SIDE   = "GGGrrrrrrrGGrrrrrr"   # Stoddard / Denbigh through
SIDE_Y = "yyyrrrrrrryyrrrrrr"
SARROW = "rrrGGrrrrrrrGGrrrr"   # Stoddard / Denbigh right arrows
SARROW_Y = "rrryyrrrrrrryyrrrr"

def plan(thru, arrow, side, sarrow, amber=4, arrow_first=False, arrow_range=None):
    # arrow_range=(min, max) makes the right arrow adaptive: it extends while the bay detector sees cars.
    arrow_ph = (arrow, ARROW) if arrow_range is None else (arrow, ARROW, arrow_range[0], arrow_range[1])
    a = [arrow_ph, (amber, ARROW_Y)]
    t = [(thru, THRU), (amber, THRU_Y)]
    s = [(side, SIDE), (amber, SIDE_Y), (sarrow, SARROW), (amber, SARROW_Y)]
    return (a + t if arrow_first else t + a) + s

# EDIT HERE to add your own options. Baseline = 90 s measured plan.
OPTIONS = {
    "baseline":       plan(28, 20, 20, 6),                          # the measured 90 s plan
    "arrow_plus8":    plan(28, 28, 20, 6),                          # fixed: right arrow +8 s (98 s cycle)
    "arrow_swap8":    plan(20, 28, 20, 6),                          # arrow +8 s taken from the May Rd through green (90 s)
    "arrow_first":    plan(28, 20, 20, 6, arrow_first=True),        # right arrow comes before the through phase
    "arrow_adaptive": plan(28, 20, 20, 6, arrow_range=(14, 30)),    # arrow 14-30 s, extends while cars are waiting
    "arrow_adaptive24": plan(28, 20, 20, 6, arrow_range=(14, 24)),  # arrow 14-24 s, capped lower to protect the opposing through traffic
}
SCALES = [1.0, 1.5, 2.0]
WARMUP, FLOW_END, SIM_END = 300, 3600, 4500

def write_tl(name, phases, path):
    lines = []
    for p in phases:
        if len(p) == 2:
            lines.append(f'        <phase duration="{p[0]}" state="{p[1]}"/>')
        else:
            lines.append(f'        <phase duration="{p[0]}" state="{p[1]}" minDur="{p[2]}" maxDur="{p[3]}"/>')
    ph = "\n".join(lines)
    kind = "actuated" if any(len(p) == 4 for p in phases) else "static"
    path.write_text(f'''<additional>
    <tlLogic id="{TLS}" type="{kind}" programID="{name}" offset="0">
{ph}
    </tlLogic>
    <WAUT startProg="{name}" refTime="0" id="w_{name}">
        <wautSwitch time="0" to="{name}"/>
    </WAUT>
    <wautJunction wautID="w_{name}" junctionID="{TLS}"/>
</additional>
''', encoding="utf-8")

def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))] if v else 0

def run_one(name, scale, seed, tl_file):
    RES.mkdir(exist_ok=True)
    trip = RES / "tripinfo.xml"
    cmd = ["sumo", "-n", str(NET), "-r", str(ROU), "-a", f"{DET},{tl_file}",
           "--no-step-log", "--no-warnings", "-e", str(SIM_END), "--seed", str(seed),
           "--scale", str(scale), "--tripinfo-output", str(trip),
           "--duration-log.statistics"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    out = p.stdout + p.stderr
    if p.returncode != 0 or "Error" in out:
        print(out[-1500:]); sys.exit("SUMO failed. Is sumo on your PATH?")
    m = re.search(r"Teleports: (\d+)", out)
    teleports = int(m.group(1)) if m else 0
    g = collections.defaultdict(lambda: ([], []))
    for t in ET.parse(trip).getroot().findall("tripinfo"):
        if float(t.get("depart")) < WARMUP: continue
        k = t.get("id").split(".")[0]
        if k.startswith("NE_straight"): k = "NE_straight"   # main + overtaking flows count as one movement
        g[k][0].append(float(t.get("waitingTime"))); g[k][1].append(float(t.get("timeLoss")))
    d = collections.defaultdict(list)
    for i in ET.parse(RES / "e2_out.xml").getroot().findall("interval"):
        if float(i.get("begin")) < WARMUP or float(i.get("begin")) >= FLOW_END: continue
        d[i.get("id")].append(int(float(i.get("jamLengthInVehiclesSum") or 0)))
    bay = [a + b for a, b in zip(d["bay_a"], d["bay_b"])]
    spill = sum(1 for a, b, c in zip(d["bay_a"], d["bay_b"], d["thru_a"]) if a + b >= 5 and c >= 1)
    row = {"option": name, "scale": scale, "seed": seed, "teleports": teleports,
           "bay_max": max(bay), "bay_p95": pct(bay, 95),
           "spill_pct": round(100 * spill / len(bay), 2)}
    for k in ("SW_right", "SW_straight", "SW_left", "NE_straight", "NE_right"):
        w, l = g[k]
        row[k + "_wait"] = S.mean(w) if w else 0
        row[k + "_loss"] = S.mean(l) if l else 0
    return row

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    a = ap.parse_args()
    RES.mkdir(exist_ok=True)
    tmp = RES / "tmp"; tmp.mkdir(exist_ok=True)
    rows = []
    for name, phases in OPTIONS.items():
        cyc = sum(p[0] for p in phases)
        tl = tmp / f"tl_{name}.add.xml"; write_tl(name, phases, tl)
        for sc in SCALES:
            for sd in range(1, a.seeds + 1):
                rows.append(run_one(name, sc, sd, tl))
            print(f"done {name} (cycle {cyc} s) x{sc}")
    keys = list(rows[0].keys())
    with open(RES / "runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    groups = collections.defaultdict(list)
    for r in rows: groups[(r["option"], r["scale"])].append(r)
    metrics = [k for k in keys if k not in ("option", "scale", "seed")]
    summ = []
    for (o, s), rs in groups.items():
        row = {"option": o, "scale": s, "runs": len(rs)}
        for m in metrics: row[m] = round(S.mean(r[m] for r in rs), 2)
        summ.append(row)
    with open(RES / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(summ[0].keys())); w.writeheader(); w.writerows(summ)
    print("\nMean over seeds. wait = waiting time (s), baseline vs options:")
    print(f"{'option':13}{'x':>4}{'RT wait':>9}{'ST wait':>9}{'LT wait':>9}{'opp ST':>8}{'bay p95':>9}{'bay max':>9}{'spill %':>9}{'tele':>6}")
    for r in sorted(summ, key=lambda r: (r["scale"], r["option"])):
        print(f"{r['option']:13}{r['scale']:>4}{r['SW_right_wait']:>9.1f}{r['SW_straight_wait']:>9.1f}"
              f"{r['SW_left_wait']:>9.1f}{r['NE_straight_wait']:>8.1f}{r['bay_p95']:>9.1f}{r['bay_max']:>9.1f}"
              f"{r['spill_pct']:>9.2f}{r['teleports']:>6.1f}")
    print("\nSaved results\\summary.csv and results\\runs.csv")

if __name__ == "__main__":
    main()
