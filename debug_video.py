import cv2
import sys

video_path = r"runs\G7wyLvwuu8k\video\video.mp4"
print(f"Testing video: {video_path}")

cap = cv2.VideoCapture(video_path)
if not cap.isOpened():
    print("Error: Could not open video.")
    sys.exit(1)

fps = cap.get(cv2.CAP_PROP_FPS)
count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
print(f"Video opened. FPS: {fps}, Total Frames: {count}")

print("Reading first 50 frames...")
for i in range(50):
    ret, frame = cap.read()
    if not ret:
        print(f"Failed to read frame {i}")
        break
    if i % 10 == 0:
        print(f"   Read frame {i}, shape={frame.shape}")

print("Read test complete.")
cap.release()
