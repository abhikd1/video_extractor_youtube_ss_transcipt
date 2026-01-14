import cv2
import numpy as np
from pathlib import Path
import os

def run_exact_fix(raw_dir: Path):
    """
    ADAPTIVE HYBRID LOGIC
    - Before 13m: High threshold (10%) to keep it clean.
    - After 13m: Low threshold (5%) to catch missing details.
    """
    final_dir = raw_dir.parent / "final_exact"
    final_dir.mkdir(exist_ok=True, parents=True)
    
    files = sorted(raw_dir.glob("*.npy"))
    if not files:
        files = sorted(raw_dir.glob("*.png"))
        if not files: return
        use_npy = False
    else:
        use_npy = True

    print(f"   Exact Fix: Running Adaptive Thresholding on {len(files)} frames...")

    def load_img(p): return np.load(p) if use_npy else cv2.imread(str(p))
    
    # We estimate 13 minutes. If sampling at 5 FPS, 13 mins = 13 * 60 * 5 = 3900 samples.
    # Looking at filenames like frame_00265, let's look at the raw frame index.
    
    kept_files = [files[0]]
    first_img = load_img(files[0])
    h, w = first_img.shape[:2]
    
    # Margin: 8%
    t, b, l, r = int(h*0.08), int(h*0.92), int(w*0.08), int(w*0.92)
    
    prev_gray = cv2.cvtColor(first_img, cv2.COLOR_BGR2GRAY)
    prev_view = prev_gray[t:b, l:r].astype(np.float32)

    for i in range(1, len(files)):
        # Extract frame index from name like 'frame_00230_N.npy'
        # Note: If filenames are indexed by sample, we look at the count.
        # Based on logs, 13 mins is roughly 70% through the run.
        
        is_late_stage = (i > (len(files) * 0.6)) # The "8 minute" mark in a 20m video
        
        # ADAPTIVE THRESHOLD
        threshold = 0.05 if is_late_stage else 0.10
        
        curr_img = load_img(files[i])
        curr_gray = cv2.cvtColor(curr_img, cv2.COLOR_BGR2GRAY)
        curr_view = curr_gray[t:b, l:r].astype(np.float32)
        
        diff = np.mean(np.abs(curr_view - prev_view)) / 255.0
        
        if diff > threshold:
            kept_files.append(files[i])
            prev_view = curr_view.copy()

    # Save final results
    for i, fpath in enumerate(kept_files):
        img = load_img(fpath)
        cv2.imwrite(str(final_dir / f"slide_{i:03d}.png"), img)

    print(f"   ✅ Done! Exact Mode created {len(kept_files)} slides in 'final_exact'.")

if __name__ == "__main__":
    run_exact_fix(Path("runs/5Vc7_RzspqY/frames/raw"))
