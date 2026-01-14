import cv2
import numpy as np

video_path = r"runs\G7wyLvwuu8k\video\video.mp4"
cap = cv2.VideoCapture(video_path)

cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
ret0, f0 = cap.read()

cap.set(cv2.CAP_PROP_POS_FRAMES, 5000)
ret5000, f5000 = cap.read()

if ret0 and ret5000:
    gray0 = cv2.cvtColor(f0, cv2.COLOR_BGR2GRAY)
    gray5000 = cv2.cvtColor(f5000, cv2.COLOR_BGR2GRAY)
    h, w = gray0.shape
    dh, dw = int(h * 0.1), int(w * 0.1)
    m0 = gray0[dh:h-dh, dw:w-dw]
    m5000 = gray5000[dh:h-dh, dw:w-dw]
    
    diff = cv2.absdiff(m0, m5000)
    change_ratio = np.count_nonzero(diff > 30) / diff.size
    print(f"Comparison: {change_ratio:.4f} pixels changed.")
else:
    print("Failed to read frames.")
cap.release()
