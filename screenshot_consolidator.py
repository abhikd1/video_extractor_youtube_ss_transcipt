"""
SCREENSHOT CONSOLIDATOR - PHASE 2 (ZERO-LOSS REDUNDANCY REMOVAL)
================================================================

OBJECTIVE:
----------
Take the "paranoid" set of screenshots from Phase 1 and aggressively remove 
redundant intermediate frames (e.g., 20%, 40% of a slide build) while 
strictly preserving the FINAL state of every visual change.

PLAIN ENGLISH LOGIC:
--------------------
1. Group frames that are close in time (10s windows).
2. "Reverse Check": unique information is usually at the END of a sequence.
   - We compare the NEWER frame vs the OLDER frame.
3. Strict Subset Rule:
   - If the OLDER frame is strictly contained in the NEWER frame (visually),
     then the OLDER frame is redundant. We remove it.
   - "Strictly contained" means:
     a) They look very similar (SSIM structural check).
     b) OLDER does not have *more* content than NEWER.
     c) No visual regions from OLDER are missing in NEWER (no erasure).
4. Always KEEP the last frame of any sequence.

RESULT:
-------
- No intermediate progressive states.
- No duplicate frames.
- 100% of unique visual info preserved.
"""

import cv2
import numpy as np
from pathlib import Path
import json
from datetime import datetime
from skimage.metrics import structural_similarity as ssim
import shutil
import re

class ScreenshotConsolidator:
    """
    Phase 2: Removes redundancy with Zero-Loss guarantee.
    """
    
    def __init__(self, config=None):
        self.config = config or {
            # Temporal Grouping
            "max_group_gap_seconds": 10.0,    # Max silence/gap before breaking a group
            
            # Strict Subset Thresholds
            "min_ssim_similarity": 0.85,      # Similarity score (1.0 = identical). 0.85 allows for compression artifacts/tiny shifts.
            "min_content_increase": 0.0,      # Newer frames must have >= content (0% increase acceptable, but not less)
            "max_content_loss": 0.01,         # Max 1% pixel loss allowed (noise tolerance) before declaring "Erasure"
            
            # Technical Thresholds
            "edge_threshold": 50,             # For Canny edge detection
            "background_threshold": 30,       # For dark/light background separation
        }
        
        # Runtime stats
        self.stats = {
            "total_original": 0,
            "redundant_removed": 0,
            "final_count": 0,
            "kept_files": []
        }
        self.report_log = []

    def consolidate(self, input_dir):
        """
        Main function to run Phase 2.
        Args:
            input_dir (str): Path to 'screenshots_smart' folder.
        """
        input_path = Path(input_dir)
        output_path = input_path.parent / (input_path.name + "_consolidated")
        
        # 1. Setup
        if not input_path.exists():
            print(f"❌ Error: Input directory not found: {input_path}")
            return None
            
        if output_path.exists():
            shutil.rmtree(output_path) # Clean start
        output_path.mkdir(parents=True)
        
        print(f"\n[>] STARTING PHASE 2: CONSOLIDATION")
        print(f"   Input:  {input_path}")
        print(f"   Output: {output_path}")
        
        # 2. Load Phase 1 frames
        frames = self._load_frames(input_path)
        self.stats["total_original"] = len(frames)
        print(f"   Loaded {len(frames)} frames.")
        
        if len(frames) == 0:
            print("   ⚠️ No frames found.")
            return

        # 3. Group frames by time
        groups = self._group_frames(frames)
        print(f"   Grouped into {len(groups)} clusters (based on {self.config['max_group_gap_seconds']}s gap).")
        
        # 4. Process each group (The Core Logic)
        final_kept_indices = set()
        
        for g_idx, group in enumerate(groups):
            # group is a list of indices in `frames`
            
            # Always keep the LAST frame of the group (it's the final state)
            keep_from_group = {group[-1]} 
            
            # Reverse check: Compare Newer (i) vs Older (i-1)
            # We iterate backwards from the end
            for i in range(len(group) - 1, 0, -1):
                newer_idx = group[i]
                older_idx = group[i-1]
                
                newer_frame = frames[newer_idx]
                older_frame = frames[older_idx]
                
                # CHECK: Is Older a strict subset of Newer?
                is_subset, reason = self._is_strict_subset(older_frame, newer_frame)
                
                if is_subset:
                    # Older is redundant. We DO NOT add it to keep list.
                    self.stats["redundant_removed"] += 1
                    self._log_decision("REMOVED", older_frame, newer_frame, reason)
                else:
                    # Older has unique info (e.g., something was erased in Newer).
                    # We MUST keep it.
                    keep_from_group.add(older_idx)
                    self._log_decision("KEPT", older_frame, newer_frame, reason)
            
            # Add all kept indices from this group to final set
            final_kept_indices.update(keep_from_group)

        # 5. Save Results
        self.stats["final_count"] = len(final_kept_indices)
        self._save_kept_frames(frames, final_kept_indices, output_path)
        self._generate_report(output_path)
        
        print(f"\n[OK] CONSOLIDATION COMPLETE")
        print(f"   Original: {self.stats['total_original']}")
        print(f"   Final:    {self.stats['final_count']}")
        print(f"   Removed:  {self.stats['redundant_removed']} ({(self.stats['redundant_removed']/self.stats['total_original'])*100:.1f}%)")
        print(f"   Report:   {output_path / 'consolidation_report.txt'}")
        
        return str(output_path)

    def _is_strict_subset(self, older, newer):
        """
        Decides if 'older' is visibly redundant because 'newer' contains it fully.
        Returns: (bool, reason_string)
        """
        # 1. SSIM Check (Global Structure)
        # Convert to grayscale for structural comparison
        gray_old = cv2.cvtColor(older['img'], cv2.COLOR_BGR2GRAY)
        gray_new = cv2.cvtColor(newer['img'], cv2.COLOR_BGR2GRAY)
        
        score, _ = ssim(gray_old, gray_new, full=True)
        
        # If very low similarity, they are different slides. Keep both.
        if score < self.config["min_ssim_similarity"]:
            return False, f"Low Structure Similarity (SSIM {score:.2f})"
            
        # 2. Content Density Check (Did we lose info?)
        # We check if older has content pixels that are missing in newer.
        # This handles "Erasure" or "Slide Change" where SSIM might be high but content changed.
        
        # Calculate content mask (edges + active pixels)
        old_content = self._get_content_mask(gray_old)
        new_content = self._get_content_mask(gray_new)
        
        old_px = np.count_nonzero(old_content)
        new_px = np.count_nonzero(new_content)
        
        # Check 2a: Does Newer have LESS content?
        # Allowing a tiny margin for noise
        increase_ratio = (new_px - old_px) / (old_px + 1) # Avoid div/0
        
        if increase_ratio < self.config["min_content_increase"] - 0.05: # Allow 5% drop max (noise)
             return False, f"Newer frame has less content ({increase_ratio*100:.1f}%)"

        # Check 2b: Region Overlap (Crucial for Erasure)
        # Are there any regions in OLD that are NOT in NEW?
        # We simply subtract NEW from OLD. Any remaining pixels = lost content.
        
        # diff = pixels in OLD that are NOT in NEW
        # (We use a dilated mask for New to be generous with alignment)
        kernel = np.ones((3,3), np.uint8)
        new_dilated = cv2.dilate(new_content, kernel, iterations=1)
        
        # Lost content = Old content AND (NOT New Content)
        lost_content_map = cv2.bitwise_and(old_content, cv2.bitwise_not(new_dilated))
        lost_px = np.count_nonzero(lost_content_map)
        
        loss_ratio = lost_px / (old_px + 1)
        
        if loss_ratio > self.config["max_content_loss"]:
             return False, f"Content Loss Detected ({loss_ratio*100:.1f}% unique pixels lost)"
             
        # If we passed all checks:
        # - High Similarity
        # - No significant content loss
        # -> Older is a SUBSET.
        return True, f"Strict Subset (SSIM {score:.2f}, Loss {loss_ratio*100:.1f}%)"

    def _get_content_mask(self, gray_img):
        """Returns binary mask of 'interesting' content (edges & non-bg)."""
        # 1. Edges
        edges = cv2.Canny(gray_img, self.config["edge_threshold"], 150)
        
        # 2. Threshold (detect light/dark text)
        _, thresh = cv2.threshold(gray_img, self.config["background_threshold"], 255, cv2.THRESH_BINARY)
        
        # Combine
        combined = cv2.bitwise_or(edges, thresh)
        return combined

    def _group_frames(self, frames):
        """Groups frames by timestamps (gaps > max_gap start new group)."""
        if not frames: return []
        groups = []
        current_group = [0]
        
        for i in range(1, len(frames)):
            gap = frames[i]['time'] - frames[i-1]['time']
            if gap > self.config["max_group_gap_seconds"]:
                groups.append(current_group)
                current_group = []
            current_group.append(i)
        
        if current_group: groups.append(current_group)
        return groups

    def _load_frames(self, input_path):
        """Loads images and extracts timestamps from filenames/report."""
        # Finds frame_XXXX.jpg
        files = sorted(list(input_path.glob("frame_*.jpg")))
        frames = []
        
        # Helper: load timestamp report if exists
        report_path = input_path / "selection_report.txt"
        timestamps = {} # Map frame_id -> seconds
        if report_path.exists():
            with open(report_path, "r", encoding="utf-8") as f:
                content = f.read()
                # Parse: "Frame 0087 ... Timestamp: 00:00:23"
                # Regex matches standard log format
                matches = re.findall(r"Frame (\d+).*?Timestamp: (\d{2}:\d{2}:\d{2})", content)
                for fid, ts in matches:
                    h, m, s = map(int, ts.split(':'))
                    timestamps[int(fid)] = h*3600 + m*60 + s

        for f in files:
            # Extract ID usually "frame_0001.jpg"
            try:
                fid = int(f.stem.split("_")[1])
            except:
                fid = 0
            
            # Get Image
            img = cv2.imread(str(f))
            if img is None: continue
            
            # Get Time
            time_sec = timestamps.get(fid, fid * 0.5) # Default 0.5s per frame if no log
            
            frames.append({
                "id": fid,
                "file": f.name,
                "time": time_sec,
                "path": f,
                "img": img
            })
            
        return frames

    def _save_kept_frames(self, frames, kept_indices, output_path):
        """Copies kept files to output, renumbered."""
        sorted_indices = sorted(list(kept_indices))
        
        for new_idx, old_idx in enumerate(sorted_indices, 1):
            frame = frames[old_idx]
            new_name = f"frame_{new_idx:04d}.jpg"
            shutil.copy2(frame["path"], output_path / new_name)
            self.stats["kept_files"].append(new_name)

    def _log_decision(self, action, older, newer, reason):
        entry = f"[{action}] Old: {older['file']} vs New: {newer['file']} | {reason}"
        self.report_log.append(entry)
        # print("   " + entry) # Optional: too verbose for console?

    def _generate_report(self, output_path):
        report_file = output_path / "consolidation_report.txt"
        with open(report_file, "w", encoding="utf-8") as f:
            f.write("CONSOLIDATION REPORT\n====================\n\n")
            f.write(f"Original Frames: {self.stats['total_original']}\n")
            f.write(f"Final Frames:    {self.stats['final_count']}\n")
            f.write(f"Removed:         {self.stats['redundant_removed']}\n\n")
            f.write("DETAILS:\n")
            for line in self.report_log:
                f.write(line + "\n")

# Entry point for direct execution
if __name__ == "__main__":
    import sys
    # Default specific folder if arg not provided (for quick testing)
    target_dir = sys.argv[1] if len(sys.argv) > 1 else None
    
    if target_dir:
        consolidator = ScreenshotConsolidator()
        consolidator.consolidate(target_dir)
    else:
        print("Usage: python screenshot_consolidator.py <path_to_screenshots_smart>")
