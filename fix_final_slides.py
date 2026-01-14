import cv2
import os
import numpy as np
from pathlib import Path
from skimage.metrics import structural_similarity as ssim

def fix_unsorted_slides(raw_dir, final_dir):
    raw_files = sorted(Path(raw_dir).glob("*.npy"))
    if not raw_files:
        print("No raw frames found to consolidate.")
        return
    
    Path(final_dir).mkdir(exist_ok=True, parents=True)
    
    print(f"Consolidating {len(raw_files)} frames using Center-Masking...")
    
    kept_indices = [0]
    
    # Load first frame for comparison
    curr_frame = np.load(raw_files[0])
    curr_gray = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY)
    
    # CROP TO CENTER 60% (This ignores the speaker's face in the corner)
    h, w = curr_gray.shape
    m = 0.2 # 20% margin on all sides
    y1, y2 = int(h*m), int(h*(1-m))
    x1, x2 = int(w*m), int(w*(1-m))
    curr_center = curr_gray[y1:y2, x1:x2]
    
    for i in range(1, len(raw_files)):
        next_frame = np.load(raw_files[i])
        next_gray = cv2.cvtColor(next_frame, cv2.COLOR_BGR2GRAY)
        next_center = next_gray[y1:y2, x1:x2]
        
        # Compare centers only
        score = ssim(curr_center, next_center)
        
        # If centers are 90% similar, it's the same slide (the 10% diff is just noise)
        if score < 0.90:
            kept_indices.append(i)
            curr_center = next_center
            
    # Save the final clean slides
    for idx, kept_i in enumerate(kept_indices):
        img = np.load(raw_files[kept_i])
        out_path = Path(final_dir) / f"slide_{idx:03d}.png"
        cv2.imwrite(str(out_path), img)
        
    print(f"DONE! Merged 130 frames down to {len(kept_indices)} unique slides.")

if __name__ == "__main__":
    fix_unsorted_slides(r"runs\G7wyLvwuu8k\frames\raw", r"runs\G7wyLvwuu8k\frames\final")
