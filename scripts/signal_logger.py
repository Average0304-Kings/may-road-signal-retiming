"""python scripts/signal_logger.py video.mp4 signals.json
Logs every red/amber/green change for each signal box -> signal_log.csv,
then prints green/amber/red durations and cycle lengths."""
import sys, json, csv
import cv2, numpy as np

video, boxes = sys.argv[1], json.load(open(sys.argv[2]))
cap = cv2.VideoCapture(video)
fps = cap.get(cv2.CAP_PROP_FPS) or 30
step = max(1, int(round(fps / 10)))   # sample about 10 times a second

def classify(roi):
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    lit = (v > 180) & (s > 90)
    if lit.sum() < 4:
        return "off"
    red = lit & ((h < 10) | (h > 165))
    amber = lit & (h >= 11) & (h <= 32)
    green = lit & (h >= 40) & (h <= 100)
    counts = {"red": red.sum(), "amber": amber.sum(), "green": green.sum()}
    best = max(counts, key=counts.get)
    return best if counts[best] >= 4 else "off"

last, log, i = {}, [], 0
while True:
    ok, frame = cap.read()
    if not ok:
        break
    if i % step == 0:
        t = i / fps
        for name, (x, y, w, h) in boxes.items():
            state = classify(frame[y:y + h, x:x + w])
            if last.get(name) != state:
                log.append((round(t, 2), name, state))
                last[name] = state
    i += 1
end_t = i / fps

with open("signal_log.csv", "w", newline="") as f:
    wr = csv.writer(f); wr.writerow(["time_s", "signal", "state"]); wr.writerows(log)

def clean(ev, end_t, min_dwell=1.0, max_off_gap=2.5):
    """Remove flicker: short 'off' gaps and very short states are merged into the state before them."""
    segs = []
    for i, (t, st) in enumerate(ev):
        e = ev[i + 1][0] if i + 1 < len(ev) else end_t
        if st == "off" and e - t < max_off_gap:
            st = None
        elif st not in ("off", "amber") and e - t < min_dwell:
            st = None
        segs.append([t, e, st])
    res = []
    for t, e, st in segs:
        if st is None:
            if res:
                res[-1][1] = e
        elif res and res[-1][2] == st:
            res[-1][1] = e
        else:
            res.append([t, e, st])
    return res

print("\nCleaned durations (seconds) per signal, ignoring first and last partial states.")
print("Trust a head only if its numbers look like a real signal (amber 3-4 s, repeating cycle).")
with open("signal_phases_clean.csv", "w", newline="") as f:
    wr = csv.writer(f); wr.writerow(["signal", "state", "start_s", "end_s", "duration_s"])
    for name in boxes:
        ev = [(t, s) for t, n, s in log if n == name]
        c = clean(ev, end_t) if ev else []
        for t, e, st in c:
            wr.writerow([name, st, round(t, 1), round(e, 1), round(e - t, 1)])
        for st in ("green", "amber", "red"):
            d = [e - t for t, e, x in c[1:-1] if x == st]
            if d:
                print(f"  {name:22s} {st:6s} n={len(d):3d} mean={np.mean(d):5.1f} min={min(d):5.1f} max={max(d):5.1f}")
        starts = [t for t, e, x in c if x == "green"]
        if len(starts) > 2:
            cyc = np.diff(starts)
            print(f"  {name:22s} green starts at: {[round(x) for x in starts][:20]}")
print("\nRaw changes: signal_log.csv. Cleaned segments: signal_phases_clean.csv. Video length: %.0f s" % end_t)
