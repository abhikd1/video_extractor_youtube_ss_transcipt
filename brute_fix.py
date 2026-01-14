import cv2
import os
import numpy as np
from pathlib import Path

def brute_force_cleanup(raw_dir, final_dir):
    files = sorted(Path(raw_dir).glob("*.npy"))
    if not files: return
    
    Path(final_dir).mkdir(exist_ok=True, parents=True)
    
    # CLEAR FINAL FOLDER FIRST
    for f in Path(final_dir).glob("*.png"):
        os.remove(f)

    print(f"Brute Force Merging {len(files)} frames...")
    
    kept = [files[0]]
    last_img = np.load(files[0])
    
    # Look at a slightly downscaled version to ignore compression noise
    last_small = cv2.resize(last_img, (640, 360))
    
    for i in range(1, len(files)):
        next_img = np.load(files[i])
        next_small = cv2.resize(next_img, (640, 360))
        
        # Simple pixel difference
        diff = cv2.absdiff(last_small, next_small)
        # 30 is the color threshold, 0.05 is 5% of pixels
        change_ratio = np.count_nonzero(diff > 30) / diff.size
        
        # If less than 15% of the screen changed, it's a replica!
        if change_ratio > 0.15:
            kept.append(files[i])
            last_small = next_small
            
    # Save results
    for idx, fpath in enumerate(kept):
        img = np.load(fpath)
        cv2.imwrite(str(Path(final_dir) / f"slide_{idx:03d}.png"), img)
        
    print(f"SUCCESS! Cleaned 130 frames down to {len(kept)} FINAL slides.")

if __name__ == "__main__":
    brute_force_cleanup(r"runs\G7wyLvwuu8k\frames\raw", r"runs\G7wyLvwuu8k\frames\final")
