import cv2
import os
import numpy as np
from pathlib import Path

def cleanup_histogram(target_dir):
    files = sorted(Path(target_dir).glob("slide_*.png"))
    if not files: 
        print("No files found.")
        return
    
    print(f"Aggressive Histogram Cleanup on {len(files)} slides...")
    
    # Load first image
    curr_img = cv2.imread(str(files[0]))
    # Convert to HSV (Better for color comparison)
    curr_hsv = cv2.cvtColor(curr_img, cv2.COLOR_BGR2HSV)
    curr_hist = cv2.calcHist([curr_hsv], [0, 1], None, [180, 256], [0, 180, 0, 256])
    cv2.normalize(curr_hist, curr_hist, 0, 1, cv2.NORM_MINMAX)
    
    deleted_count = 0
    
    for i in range(1, len(files)):
        next_path = str(files[i])
        next_img = cv2.imread(next_path)
        if next_img is None: continue
        
        next_hsv = cv2.cvtColor(next_img, cv2.COLOR_BGR2HSV)
        next_hist = cv2.calcHist([next_hsv], [0, 1], None, [180, 256], [0, 180, 0, 256])
        cv2.normalize(next_hist, next_hist, 0, 1, cv2.NORM_MINMAX)
        
        # Compare histograms (Correlation: 1.0 is perfect match)
        score = cv2.compareHist(curr_hist, next_hist, cv2.HISTCMP_CORREL)
        
        # If score is > 0.999, they are visually identical slides
        if score > 0.999:
            os.remove(next_path)
            deleted_count += 1
        else:
            curr_hist = next_hist
             
    print(f"DONE! Deleted {deleted_count} duplicates. You now have {len(files) - deleted_count} clean slides remaining.")

if __name__ == "__main__":
    cleanup_histogram(r"runs\G7wyLvwuu8k\frames\final")
