"""
FAST SCREENSHOT CONSOLIDATOR (Phase 2) - NO OCR
================================================

Uses only visual hashing (imagehash) for super-fast deduplication.
Perfect for when OCR is too slow.
"""

import cv2
import numpy as np
from pathlib import Path
import shutil
from skimage.metrics import structural_similarity as ssim
import imagehash
from PIL import Image

class FastConsolidator:
    """
    PHASE 2: FAST VISUAL-ONLY CLEANUP
    Uses imagehash + SSIM (no OCR = 10x faster)
    """
    
    def __init__(self, config=None):
        self.config = config or {
            "min_ssim": 0.95,           # High visual similarity
            "max_hash_dist": 3,         # Very strict hash matching
        }
        
        self.stats = {
            "input": 0,
            "output": 0,
            "merged": 0
        }

    def consolidate(self, input_dir):
        """Fast consolidation using only visual hashing."""
        input_path = Path(input_dir)
        output_path = input_path.parent / (input_path.name + "_consolidated")
        
        if output_path.exists(): shutil.rmtree(output_path)
        output_path.mkdir(parents=True)
        
        print(f"\n[PHASE 2] FAST VISUAL CLEANUP")
        print(f"Input: {input_path}")
        print(f"Output: {output_path}")
        print(f"Method: ImageHash + SSIM (No OCR)")

        # Load frames
        frames = self._load_frames(input_path)
        self.stats["input"] = len(frames)
        print(f"Loaded {len(frames)} frames")
        
        if not frames:
            print("[ERROR] No frames found")
            return None

        # Compute hashes
        print(f"Computing hashes...")
        for i, f in enumerate(frames):
            f["hash"] = self._compute_hash(f["img"])
            if i % 20 == 0: print(f"  {i}/{len(frames)}...")

        # Merge duplicates
        print(f"Merging duplicates...")
        final_frames = self._merge_duplicates(frames)
        self.stats["output"] = len(final_frames)
        self.stats["merged"] = len(frames) - len(final_frames)

        # Save
        self._save_results(final_frames, output_path)
        
        print(f"\n[PHASE 2] COMPLETE")
        print(f"Input:  {self.stats['input']}")
        print(f"Output: {self.stats['output']}")
        print(f"Merged: {self.stats['merged']}")
        return str(output_path)

    def _load_frames(self, input_dir):
        files = sorted(input_dir.glob("frame_*.jpg"))
        frames = []
        for f in files:
            img = cv2.imread(str(f))
            if img is not None:
                try: fid = int(f.stem.split("_")[1])
                except: fid = 0
                frames.append({"path": f, "img": img, "id": fid})
        return frames

    def _compute_hash(self, img):
        try:
            pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            return imagehash.phash(pil_img, hash_size=16)
        except: return None

    def _merge_duplicates(self, frames):
        """Merge visually identical frames."""
        if not frames: return []
        
        kept = [frames[0]]
        
        for i in range(1, len(frames)):
            curr = frames[i]
            prev = kept[-1]
            
            # Check hash similarity
            is_duplicate = False
            if curr["hash"] and prev["hash"]:
                hash_dist = curr["hash"] - prev["hash"]
                if hash_dist <= self.config["max_hash_dist"]:
                    # Double-check with SSIM
                    gray_c = cv2.cvtColor(curr["img"], cv2.COLOR_BGR2GRAY)
                    gray_p = cv2.cvtColor(prev["img"], cv2.COLOR_BGR2GRAY)
                    s = ssim(gray_c, gray_p)
                    if s > self.config["min_ssim"]:
                        is_duplicate = True
            
            if is_duplicate:
                # Keep the later one (more complete)
                kept[-1] = curr
            else:
                kept.append(curr)
        
        return kept

    def _save_results(self, frames, out_dir):
        for i, f in enumerate(frames, 1):
            new_name = f"slide_{i:04d}.jpg"
            shutil.copy2(f["path"], out_dir / new_name)
        
        # Save report
        with open(out_dir / "consolidation_report.txt", "w") as f:
            f.write(f"Input: {self.stats['input']}\n")
            f.write(f"Output: {self.stats['output']}\n")
            f.write(f"Merged: {self.stats['merged']}\n")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python fast_consolidator.py <input_dir>")
    else:
        fc = FastConsolidator()
        fc.consolidate(sys.argv[1])
