"""python scripts/grab_frame.py video.mp4 [seconds]  -> frame.png"""
import sys, cv2
cap = cv2.VideoCapture(sys.argv[1])
sec = float(sys.argv[2]) if len(sys.argv) > 2 else 5
cap.set(cv2.CAP_PROP_POS_MSEC, sec * 1000)
ok, frame = cap.read()
if not ok:
    sys.exit("Could not read that frame")
cv2.imwrite("frame.png", frame)
print("Saved frame.png", frame.shape[1], "x", frame.shape[0])
