"""Set up your signal boxes and zones by clicking on a still frame.
Usage:
  python scripts/pick.py frame.png signals   -> saves signals.json
  python scripts/pick.py frame.png zones     -> saves zones.json
"""
import sys, json, cv2

img = cv2.imread(sys.argv[1])
mode = sys.argv[2]
scale = min(1.0, 1400 / img.shape[1])
show = cv2.resize(img, None, fx=scale, fy=scale)

if mode == "signals":
    out = {}
    print("Drag a SMALL box tightly around one signal light, press ENTER. Press ESC when finished.")
    while True:
        name = input("Name this signal (e.g. MaySW_through, MaySW_rightarrow) or blank to finish: ").strip()
        if not name:
            break
        x, y, w, h = cv2.selectROI("signals", show, showCrosshair=False)
        if w == 0 or h == 0:
            continue
        out[name] = [int(x / scale), int(y / scale), int(w / scale), int(h / scale)]
    json.dump(out, open("signals.json", "w"), indent=2)
    print("Saved signals.json")

elif mode == "zones":
    out = {}
    print("Names to use: in_MaySW, in_MayNE, in_Stoddard, in_Denbigh, out_MaySW, out_MayNE, out_Stoddard, out_Denbigh, rt_queue")
    while True:
        name = input("Zone name (blank to finish): ").strip()
        if not name:
            break
        pts = []
        canvas = show.copy()
        def click(event, x, y, flags, param):
            if event == cv2.EVENT_LBUTTONDOWN:
                pts.append((x, y))
                cv2.circle(canvas, (x, y), 4, (0, 0, 255), -1)
                if len(pts) > 1:
                    cv2.line(canvas, pts[-2], pts[-1], (0, 0, 255), 2)
        cv2.namedWindow("zones")
        cv2.setMouseCallback("zones", click)
        print("Click the corners of the zone, then press ENTER.")
        while True:
            cv2.imshow("zones", canvas)
            if cv2.waitKey(30) in (13, 10):
                break
        if len(pts) >= 3:
            out[name] = [[int(x / scale), int(y / scale)] for x, y in pts]
    json.dump(out, open("zones.json", "w"), indent=2)
    print("Saved zones.json")
cv2.destroyAllWindows()
