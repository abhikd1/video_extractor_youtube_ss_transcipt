import cv2
import numpy as np
from pathlib import Path
import os

def run_goldilocks_fix(raw_dir: Path):
    """
    GOLDILOCKS MODE (Perfect Middle Ground)
    - 8.5% Threshold: The sweet spot between 6% (too many) and 12% (too few).
    - Focused Mask: 10% margins to skip face/noise but see all content.
    """
    final_dir = raw_dir.parent / "final_goldilocks"
    final_dir.mkdir(exist_ok=True, parents=True)
    
    files = sorted(raw_dir.glob("*.npy"))
    if not files:
        files = sorted(raw_dir.glob("*.png"))
        if not files: return
        use_npy = False
    else:
        use_npy = True

    print(f"   Running Goldilocks Fix on {len(files)} frames...")

    def load_img(p): return np.load(p) if use_npy else cv2.imread(str(p))
    
    first_img = load_img(files[0])
    h, w = first_img.shape[:2]
    
    # Standard 10% margins
    t, b, l, r = int(h*0.10), int(h*0.90), int(w*0.10), int(w*0.90)
    
    kept_files = [files[0]]
    prev_gray = cv2.cvtColor(first_img, cv2.COLOR_BGR2GRAY)
    prev_view = prev_gray[t:b, l:r].astype(np.float32)

    for i in range(1, len(files)):
        curr_img = load_img(files[i])
        curr_gray = cv2.cvtColor(curr_img, cv2.COLOR_BGR2GRAY)
        curr_view = curr_gray[t:b, l:r].astype(np.float32)
        
        diff = np.mean(np.abs(curr_view - prev_view)) / 255.0
        
        # SWEET SPOT THRESHOLD: 8.5%
        if diff > 0.085:
            kept_files.append(files[i])
            prev_view = curr_view.copy()

    # Save final results
    for i, fpath in enumerate(kept_files):
        img = load_img(fpath)
        cv2.imwrite(str(final_dir / f"slide_{i:03d}.png"), img)

    print(f"   Success! Goldilocks Mode created {len(kept_files)} slides in 'final_goldilocks'.")

if __name__ == "__main__":
    run_goldilocks_fix(Path("runs/5Vc7_RzspqY/frames/raw"))
