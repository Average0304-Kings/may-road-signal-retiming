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

print("\nDurations (seconds) per signal, ignoring the first and last partial states:")
for name in boxes:
    ev = [(t, s) for t, n, s in log if n == name]
    segs = [(ev[k][1], ev[k + 1][0] - ev[k][0]) for k in range(len(ev) - 1)][1:-1]
    for st in ("green", "amber", "red"):
        d = [round(x, 1) for s, x in segs if s == st]
        if d:
            print(f"  {name:22s} {st:6s} n={len(d):3d} mean={np.mean(d):5.1f} min={min(d):5.1f} max={max(d):5.1f}")
    starts = [t for t, s in ev if s == "green"]
    if len(starts) > 2:
        cyc = np.diff(starts)
        print(f"  {name:22s} cycle (green start to green start): mean={cyc.mean():.1f} min={cyc.min():.1f} max={cyc.max():.1f}")
print("\nFull log saved to signal_log.csv. Total video length: %.0f s" % end_t)
