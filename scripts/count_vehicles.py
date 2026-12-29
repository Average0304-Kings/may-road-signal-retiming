"""python scripts/count_vehicles.py video.mp4 zones.json
Tracks cars/trucks/buses, works out each vehicle's turn (entry zone -> exit zone),
counts per 15 min, and logs vehicles stopped in the rt_queue zone each second.
Outputs: turning_counts.csv, queue_log.csv"""
import sys, json, csv, collections
import cv2, numpy as np
from ultralytics import YOLO

video, zones = sys.argv[1], json.load(open(sys.argv[2]))
polys = {k: np.array(v, dtype=np.int32) for k, v in zones.items()}
model = YOLO("yolov8n.pt")            # small model, downloads automatically first time
cap = cv2.VideoCapture(video)
fps = cap.get(cv2.CAP_PROP_FPS) or 30
STRIDE = max(1, int(round(fps / 10)))  # process about 10 frames a second
dt = STRIDE / fps

def zone_of(pt, prefix):
    for name, poly in polys.items():
        if name.startswith(prefix) and cv2.pointPolygonTest(poly, pt, False) >= 0:
            return name[len(prefix):]
    return None

entry, exit_, exit_t, prev, still = {}, {}, {}, {}, collections.defaultdict(int)
queue_rows, last_q_sec = [], -1
n = 0
for r in model.track(source=video, persist=True, classes=[2, 5, 7],
                     vid_stride=STRIDE, stream=True, verbose=False):
    t = n * dt; n += 1
    queued = 0
    if r.boxes is not None and r.boxes.id is not None:
        for (x1, y1, x2, y2), tid in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.id.cpu().numpy()):
            tid = int(tid); pt = (float((x1 + x2) / 2), float(y2))   # bottom centre of the box
            e = zone_of(pt, "in_")
            if e and tid not in entry:
                entry[tid] = e
            o = zone_of(pt, "out_")
            if o:
                exit_[tid] = o; exit_t[tid] = t
            if tid in prev and np.hypot(pt[0] - prev[tid][0], pt[1] - prev[tid][1]) < 2.0:
                still[tid] += 1
            else:
                still[tid] = 0
            prev[tid] = pt
            if "rt_queue" in polys and cv2.pointPolygonTest(polys["rt_queue"], pt, False) >= 0 and still[tid] >= 5:
                queued += 1
    if int(t) != last_q_sec:
        queue_rows.append((int(t), queued)); last_q_sec = int(t)

counts = collections.Counter()
for tid, e in entry.items():
    if tid in exit_ and exit_[tid] != e:
        counts[(int(exit_t[tid] // 900), e, exit_[tid])] += 1
with open("turning_counts.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["bin_15min", "from", "to", "vehicles"])
    for (b, e, o), c in sorted(counts.items()):
        w.writerow([b + 1, e, o, c])
with open("queue_log.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["time_s", "stopped_in_rt_queue"]); w.writerows(queue_rows)
print("Saved turning_counts.csv and queue_log.csv")
