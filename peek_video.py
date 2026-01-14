import cv2
video_path = r"runs\G7wyLvwuu8k\video\video.mp4"
cap = cv2.VideoCapture(video_path)
cap.set(cv2.CAP_PROP_POS_FRAMES, 5000)
ret, frame = cap.read()
if ret:
    cv2.imwrite("peek_frame_5000.png", frame)
    print("Saved frame 5000 to peek_frame_5000.png")
else:
    print("Failed to read frame 5000")
cap.release()
