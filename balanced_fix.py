import cv2
import numpy as np
from pathlib import Path
import os

def run_balanced_phase2(raw_dir: Path):
    """
    BALANCED CONSOLIDATION (The Middle Ground)
    - 6% Threshold: Catches new lines/bullets but ignores small noise.
    - 8% Mask: Ignores outer edges (where faces live) but sees most content.
    """
    final_dir = raw_dir.parent / "final_balanced"
    final_dir.mkdir(exist_ok=True, parents=True)
    
    files = sorted(raw_dir.glob("*.npy"))
    if not files:
        files = sorted(raw_dir.glob("*.png"))
        if not files: return
        use_npy = False
    else:
        use_npy = True

    print(f"   Balanced Mode: Analyzing {len(files)} frames...")

    def load_img(p): return np.load(p) if use_npy else cv2.imread(str(p))
    
    first_img = load_img(files[0])
    h, w = first_img.shape[:2]
    
    # 8% margin - The "Safe Zone"
    t, b = int(h * 0.08), int(h * 0.92)
    l, r = int(w * 0.08), int(w * 0.92)
    
    kept_files = [files[0]]
    prev_gray = cv2.cvtColor(first_img, cv2.COLOR_BGR2GRAY)
    prev_view = prev_gray[t:b, l:r].astype(np.float32)

    for i in range(1, len(files)):
        curr_img = load_img(files[i])
        curr_gray = cv2.cvtColor(curr_img, cv2.COLOR_BGR2GRAY)
        curr_view = curr_gray[t:b, l:r].astype(np.float32)
        
        diff = np.mean(np.abs(curr_view - prev_view)) / 255.0
        
        # BALANCED THRESHOLD: 0.06 (6%)
        if diff > 0.06:
            kept_files.append(files[i])
            prev_view = curr_view.copy()

    # Save to a NEW folder
    for i, fpath in enumerate(kept_files):
        img = load_img(fpath)
        cv2.imwrite(str(final_dir / f"slide_{i:03d}.png"), img)

    print(f"   Done! Balanced Mode created {len(kept_files)} perfect slides in 'final_balanced' folder.")

if __name__ == "__main__":
    run_balanced_phase2(Path("runs/5Vc7_RzspqY/frames/raw"))
