import cv2
import numpy as np
from pathlib import Path

video_path = "extracted_videos/frRzH6gD9yE/frRzH6gD9yE.mp4"
cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    print("Could not open video")
    exit()

fps = cap.get(cv2.CAP_PROP_FPS)
last_gray = None
print(f"FPS: {fps}")

for i in range(300): # Check first 300 sampled frames (~1 minute)
    ret, frame = cap.read()
    if not ret: break
    
    # Sample every 10 frames
    for _ in range(9): cap.read()
    
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    if last_gray is not None:
        diff = cv2.absdiff(gray, last_gray)
        _, thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
        change = np.count_nonzero(thresh) / gray.size
        print(f"Frame {i*10} ({i*10/fps:.1f}s): Change {change*100:.4f}%")
    
    last_gray = gray

cap.release()
