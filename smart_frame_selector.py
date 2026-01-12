import cv2
import os
import numpy as np
from pathlib import Path
from collections import deque

# ===== TUNED CONSTANTS =====
SCROLL_THRESHOLD = 1.8          # Vertical motion to detect scroll
FRAME_BUFFER_SIZE = 3           # For flash recovery
STABILITY_THRESHOLD = 3         # ~0.6s at 5 FPS

def run_phase1(context):
    video = str(context["video"])
    out_dir = context["frames"] / "raw"
    os.makedirs(out_dir, exist_ok=True)

    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    SAMPLE_EVERY = max(1, int(fps / 5))  # Target ~5 FPS

    frame_idx = 0
    saved = 0
    last_saved_gray = None
    prev_full_gray = None
    potential_frame = None
    potential_gray = None
    stability_counter = 0
    scroll_latched = False

    frame_buffer = deque(maxlen=FRAME_BUFFER_SIZE)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1
        if frame_idx % SAMPLE_EVERY != 0:
            continue

        gray_full = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray_full.shape
        dh, dw = int(h * 0.1), int(w * 0.1)
        masked = gray_full[dh:h-dh, dw:w-dw]

        # ---- SCROLL DETECTION (Full-frame optical flow) ----
        if prev_full_gray is not None:
            flow = cv2.calcOpticalFlowFarneback(
                prev_full_gray, gray_full, None,
                0.5, 3, 15, 3, 5, 1.2, 0
            )
            flow_cropped = flow[dh:h-dh, dw:w-dw]
            vertical_motion = np.mean(np.abs(flow_cropped[..., 1]))
            if vertical_motion > SCROLL_THRESHOLD:
                scroll_latched = True
                stability_counter = 0  # Reset plateau on scroll

        # ---- FRAME BUFFER FOR FLASH RECOVERY ----
        frame_buffer.append({
            "full": frame.copy(),
            "masked": masked.copy()
        })

        # First frame → save immediately
        if last_saved_gray is None:
            suffix = "S" if scroll_latched else "N"
            cv2.imwrite(str(out_dir / f"frame_{saved:05d}_{suffix}.png"), frame)
            saved += 1
            last_saved_gray = masked.copy()
            prev_full_gray = gray_full.copy()
            scroll_latched = False
            continue

        # ---- ACTIVITY DETECTION (0.5% delta) ----
        diff = cv2.absdiff(masked, last_saved_gray)
        change_ratio = np.count_nonzero(diff > 30) / diff.size

        if change_ratio > 0.005:
            if potential_gray is None:
                # Use middle of buffer for flash recovery
                buf_list = list(frame_buffer)
                candidate = buf_list[len(buf_list)//2] if len(buf_list) >= FRAME_BUFFER_SIZE else buf_list[-1]
                potential_frame = candidate["full"]
                potential_gray = candidate["masked"]
                stability_counter = 1
            else:
                p_diff = cv2.absdiff(masked, potential_gray)
                p_change = np.count_nonzero(p_diff > 30) / p_diff.size
                if p_change < 0.001:
                    stability_counter += 1
                else:
                    candidate = list(frame_buffer)[-1]
                    potential_frame = candidate["full"]
                    potential_gray = candidate["masked"]
                    stability_counter = 1

            # Save after stable plateau
            if stability_counter >= STABILITY_THRESHOLD:
                suffix = "S" if scroll_latched else "N"
                cv2.imwrite(str(out_dir / f"frame_{saved:05d}_{suffix}.png"), potential_frame)
                saved += 1
                last_saved_gray = potential_gray.copy()
                potential_gray = None
                stability_counter = 0
                scroll_latched = False
        else:
            potential_gray = None
            stability_counter = 0

        prev_full_gray = gray_full.copy()

    cap.release()
    print(f"   Phase 1 [Knowledge Machine v3.1]: Captured {saved} stable updates.")
    return out_dir
