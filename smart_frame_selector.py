import cv2
import os
import numpy as np
from pathlib import Path

def run_phase1(context):
    video = str(context["video"])
    out_dir = context["frames"] / "raw"
    os.makedirs(out_dir, exist_ok=True)

    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS)

    frame_idx = 0
    saved = 0
    last_saved_gray = None
    
    # Stability Buffer
    potential_frame = None
    potential_gray = None
    stable_samples = 0
    # At 5 FPS, 3 samples = 0.6 seconds of stability
    STABILITY_THRESHOLD = 3 

    SAMPLE_EVERY = int(fps / 5) # 5 FPS
    if SAMPLE_EVERY < 1: SAMPLE_EVERY = 1

    while True:
        ret, frame = cap.read()
        if not ret: break

        frame_idx += 1
        if frame_idx % SAMPLE_EVERY != 0: continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        # Mask out UI/Borders (Focus on center 80%)
        dh, dw = int(h*0.1), int(w*0.1)
        masked = gray[dh:h-dh, dw:w-dw]

        if last_saved_gray is None:
            cv2.imwrite(str(out_dir / f"frame_{saved:05d}.png"), frame)
            saved += 1
            last_saved_gray = masked.copy()
            continue

        # 1. Check for Activity
        diff = cv2.absdiff(masked, last_saved_gray)
        change_ratio = np.count_nonzero(diff > 30) / diff.size
        
        # High Sensitivity (0.5%) to catch any new text
        if change_ratio > 0.005:
            # 2. Stability Detection (Wait for plateau)
            if potential_gray is None:
                potential_frame = frame.copy()
                potential_gray = masked.copy()
                stable_samples = 1
            else:
                p_diff = cv2.absdiff(masked, potential_gray)
                p_change = np.count_nonzero(p_diff > 30) / p_diff.size
                
                if p_change < 0.001: # It's not changing anymore
                    stable_samples += 1
                else:
                    # Reset, it's still moving
                    potential_frame = frame.copy()
                    potential_gray = masked.copy()
                    stable_samples = 1
            
            # If it stays still for 0.6s, capture the result
            if stable_samples >= STABILITY_THRESHOLD:
                cv2.imwrite(str(out_dir / f"frame_{saved:05d}.png"), potential_frame)
                saved += 1
                last_saved_gray = potential_gray.copy()
                potential_gray = None
                stable_samples = 0
        else:
            # No activity
            potential_gray = None
            stable_samples = 0

    cap.release()
    print(f"   Phase 1 [Zero-Loss]: Captured {saved} stable visual updates.")
    return out_dir
