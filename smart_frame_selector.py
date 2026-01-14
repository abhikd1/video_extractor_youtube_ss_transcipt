import cv2
import numpy as np
import os
from pathlib import Path

# --- THE INFORMATION HUNTER (Phase 1) ---
# Job: Capture the Board, Ignore the Human.
# Strategy: Evidence based on High-Frequency Edges (Ink Density)
# Instead of watching for pixel change, we watch for Information Delta.

def run_phase1(context, mode_config=None):
    video_path = str(context["video"])
    out_dir = context["frames"] / "raw"
    os.makedirs(out_dir, exist_ok=True)
    
    # Defaults
    if mode_config is None:
        mode_config = {
            "fps": 2,
            "change_threshold": 0.02,
            "crop_margin": 0.00
        }
    
    FPS = mode_config["fps"]
    CHANGE_THRESHOLD = mode_config["change_threshold"]
    CROP_MARGIN = mode_config.get("crop_margin", 0.00)

    # 1. Clear old raw evidence
    for f in out_dir.glob("*.npy"):
        os.remove(f)

    print(f"   [Phase 1] INFORMATION-PRIORITY MODE: {FPS} FPS @ {CHANGE_THRESHOLD*100}% Delta.")
    print(f"             Strategy: Human-Blind (Edge Analysis)")
    
    heartbeat_path = context["frames"] / "status_heartbeat.txt"

    cap = cv2.VideoCapture(video_path)
    video_fps = cap.get(cv2.CAP_PROP_FPS)
    SAMPLE_EVERY = max(1, int(video_fps / FPS))
    
    frame_idx = 0
    saved_count = 0
    
    # Information & Stability tracking
    pending_view = None
    pending_ink_max = 0
    pending_idx = 0
    last_saved_view = None
    last_saved_ink = 0
    stable_counter = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1
        if frame_idx % SAMPLE_EVERY != 0:
            continue

        # Heartbeat update
        if (frame_idx // SAMPLE_EVERY) % 60 == 0:
            with open(heartbeat_path, "w") as f:
                f.write(f"Processing frame {frame_idx}")

        # --- PRE-PROCESS (Information Detection) ---
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        
        # Apply Margin
        margin_h = int(h * CROP_MARGIN)
        margin_w = int(w * CROP_MARGIN)
        if margin_h * 2 >= h or margin_w * 2 >= w:
            margin_h, margin_w = 0, 0
            
        evidence_view = gray[margin_h:h-margin_h, margin_w:w-margin_w].astype(np.uint8)
        
        # Detect "Ink" (Sharp Edges)
        # Humans are smooth/blurry blobs. Text is sharp high-frequency edges.
        edges = cv2.Canny(evidence_view, 50, 150)
        curr_ink_density = np.sum(edges > 0)

        if last_saved_view is None:
            # First frame of the video
            save_frame(out_dir, evidence_view, frame_idx)
            last_saved_view = evidence_view.astype(np.float32)
            last_saved_ink = curr_ink_density
            saved_count += 1
            continue

        # Calculate Information Delta
        # If human blocks board -> Density DECREASES.
        # If text is added -> Density INCREASES.
        ink_delta = abs(curr_ink_density - last_saved_ink) / (last_saved_ink + 1e-6)
        
        # We only care if the Information has changed more than the threshold
        if ink_delta > CHANGE_THRESHOLD:
            # INFORMATION CHANGE DETECTED.
            # Strategy: Latch and wait for the PEAK information moment (Human clearing board).
            if pending_view is None or curr_ink_density > pending_ink_max:
                pending_view = evidence_view.copy()
                pending_ink_max = curr_ink_density
                pending_idx = frame_idx
            
            stable_counter += 1
            # Once we've seen ~3 samples of flux (about 1-2 seconds), commit the Peak Frame.
            # This ensures we pick the moment when the human moved away.
            if stable_counter >= 3:
                save_frame(out_dir, pending_view, pending_idx)
                last_saved_ink = pending_ink_max
                last_saved_view = pending_view.astype(np.float32)
                saved_count += 1
                
                # Reset
                pending_view = None
                pending_ink_max = 0
                stable_counter = 0
        else:
            # Information is steady. Human might be moving, but text is the same.
            stable_counter = 0
            pending_view = None
            pending_ink_max = 0

    cap.release()
    print(f"   [Phase 1] Done! Collected {saved_count} information-rich slides.")
    return out_dir

def save_frame(out_dir: Path, img: np.ndarray, frame_idx: int):
    # Save as .npy to preserve 100% data quality (no JPEG artifacts for Phase 2)
    filename = out_dir / f"frame_{frame_idx:08d}_N.npy"
    np.save(str(filename), img)