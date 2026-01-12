import cv2
import numpy as np
from pathlib import Path
from skimage.metrics import structural_similarity as ssim

def run_phase2(raw_dir: Path):
    final_dir = raw_dir.parent / "final"
    final_dir.mkdir(exist_ok=True)

    files = sorted(raw_dir.glob("*.png"))
    print(f"   Found {len(files)} raw updates from Phase 1.")
    if not files:
        return final_dir

    # Output selection
    kept_files = []
    
    if len(files) > 0:
        # Start with the first capture
        first_img = cv2.imread(str(files[0]))
        curr_gray = cv2.cvtColor(first_img, cv2.COLOR_BGR2GRAY)
        # Center crop for comparison (ignore UI noise)
        h, w = curr_gray.shape
        dh, dw = int(h*0.1), int(w*0.1)
        curr_masked = curr_gray[dh:h-dh, dw:w-dw]
        
        kept_files.append(files[0])
        
        for i in range(1, len(files)):
            next_img = cv2.imread(str(files[i]))
            next_gray = cv2.cvtColor(next_img, cv2.COLOR_BGR2GRAY)
            next_masked = next_gray[dh:h-dh, dw:w-dw]
            
            # 1. Structural Similarity (95% rule)
            score, _ = ssim(curr_masked, next_masked, full=True)
            
            # 2. Content Density (Canney Edges)
            curr_edges = cv2.Canny(curr_masked, 50, 150)
            next_edges = cv2.Canny(next_masked, 50, 150)
            curr_ink = np.count_nonzero(curr_edges)
            next_ink = np.count_nonzero(next_edges)
            
            # --- THE DECISION ENGINE ---
            # Scenario A: Replica or Progressive Build (High similarity)
            if score > 0.95:
                # If the new one has more or equal info, it is the 'Complete' version
                # We replace the previous one to keep the 'Best state'
                if next_ink >= (curr_ink * 0.98):
                    kept_files[-1] = files[i]
                    curr_masked = next_masked.copy()
                    curr_ink = next_ink
                else:
                    # New one has significantly less info? 
                    # Maybe some code was deleted. We keep BOTH to be 'Zero-Loss'.
                    kept_files.append(files[i])
                    curr_masked = next_masked.copy()
                    curr_ink = next_ink
            
            # Scenario B: Significant change (New slide/New code block)
            else:
                kept_files.append(files[i])
                curr_masked = next_masked.copy()
                curr_ink = next_ink

    # Save to Disk
    for idx, fpath in enumerate(kept_files):
        img = cv2.imread(str(fpath))
        cv2.imwrite(str(final_dir / f"slide_{idx:03d}.png"), img)
        
    print(f"   Saved {len(kept_files)} unique, information-dense slides.")
    return final_dir
