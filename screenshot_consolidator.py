"""
SCREENSHOT CONSOLIDATOR - PHASE 2 ENHANCED (WITH GLOBAL DEDUPLICATION)
======================================================================

ENHANCED OBJECTIVE:
1. Remove redundant intermediate frames (strict subset removal)
2. Globally deduplicate near-identical consecutive frames
3. Guarantee: ONE final frame per unique visual state
"""

import cv2
import numpy as np
from pathlib import Path
from skimage.metrics import structural_similarity as ssim
import shutil
import re

class ScreenshotConsolidator:
    """Phase 2 + Global Deduplication"""
    
    def __init__(self, config=None):
        self.config = config or {
            "max_group_gap_seconds": 15.0,
            "min_ssim_similarity": 0.75,      # Aggressive Subset: 75% match is enough IF it's a subset
            "min_content_increase": 0.0,
            "max_content_loss": 0.01,
            "global_dedupe_ssim": 0.85,       # Aggressive Dedupe: 85% sim is duplicate IF it's a subset
            "max_consecutive_gap": 10.0,
            "edge_based_dedupe": True,
            "edge_threshold": 50,
            "background_threshold": 30,
        }
        self.stats = {
            "total_original": 0,
            "redundant_removed": 0,
            "duplicate_removed": 0,
            "final_count": 0,
            "kept_files": []
        }
        self.report_log = []

    # ---------------------- MAIN PIPELINE ----------------------
    def consolidate(self, input_dir):
        input_path = Path(input_dir)
        output_path = input_path.parent / (input_path.name + "_consolidated")
        
        if not input_path.exists(): 
            print(f"[ERROR] Input directory not found: {input_path}")
            return None

        # Clean start
        if output_path.exists(): shutil.rmtree(output_path)
        output_path.mkdir(parents=True)
        
        print(f"\n[>] STARTING ENHANCED CONSOLIDATION (2-Layer)")
        print(f"    Source: {input_path}")
        print(f"    Output: {output_path}")

        frames = self._load_frames(input_path)
        self.stats["total_original"] = len(frames)
        print(f"    Loaded {len(frames)} frames")
        
        if len(frames) == 0: 
            return None

        # Layer 1: Reverse subset elimination
        phase1_kept = self._run_layer1_subsets(frames)
        print(f"    [Layer 1] Subset removal: Reduced to {len(phase1_kept)} frames")

        # Layer 2: Global consecutive deduplication
        final_frames = self._run_layer2_deduplication(phase1_kept)
        self.stats["final_count"] = len(final_frames)
        print(f"    [Layer 2] Global dedupe:  Final count {len(final_frames)} unique frames")

        # Save and report
        self._save_final_frames(final_frames, output_path)
        self._generate_report(output_path, frames)
        
        print(f"[OK] Consolidation complete.\n")
        
        return {
            "stats": self.stats,
            "output_dir": str(output_path)
        }

    # ---------------------- LAYER 1 ----------------------
    def _run_layer1_subsets(self, frames):
        groups = self._group_frames(frames)
        phase1_kept_indices = set()
        
        for group in groups:
            keep_from_group = {group[-1]}  # last frame always kept
            
            for i in range(len(group)-1,0,-1):
                newer_idx = group[i]; older_idx = group[i-1]
                is_subset, reason = self._is_strict_subset(frames[older_idx], frames[newer_idx])
                
                if is_subset:
                    self.stats["redundant_removed"] += 1
                    self._log_decision("REMOVED (Subset)", frames[older_idx], frames[newer_idx], reason)
                else:
                    keep_from_group.add(older_idx)
                    self._log_decision("KEPT (Unique)", frames[older_idx], frames[newer_idx], reason)
            
            phase1_kept_indices.update(keep_from_group)
            
        return [frames[i] for i in sorted(list(phase1_kept_indices))]

    # ---------------------- LAYER 2 ----------------------
    def _run_layer2_deduplication(self, frames):
        if len(frames)<=1: return frames
        
        # Ensure time sorted
        frames.sort(key=lambda x: x['time'])
        
        final_frames = [frames[0]]
        
        for i in range(1, len(frames)):
            current = frames[i]
            last_kept = final_frames[-1]
            
            # Check time gap first
            time_gap = current['time'] - last_kept['time']
            if time_gap > self.config["max_consecutive_gap"]:
                final_frames.append(current)
                self._log_decision("KEPT (Time Gap)", last_kept, current, f"Gap {time_gap:.1f}s")
                continue
            
            # Check similarity
            if self.config["edge_based_dedupe"]:
                similarity = self._edge_based_similarity(last_kept['img'], current['img'])
            else:
                similarity = self._calculate_ssim(last_kept['img'], current['img'])
                
            # AGGRESSIVE DEDUPE (SSIM > global_dedupe_ssim)
            # But with SAFETY CHECK: Ensure we don't lose content relative to the one we are dropping.
            if similarity >= self.config["global_dedupe_ssim"]:
                # We are considering dropping 'last_kept' and keeping 'current' (or vice versa).
                # Usually in a sequence, 'current' is the later state.
                # Check: Does 'current' contain all content of 'last_kept'?
                
                is_subset, reason = self._is_strict_subset(last_kept, current)
                
                if is_subset:
                    # Safe to replace last_kept with current
                    final_frames[-1] = current
                    self.stats["duplicate_removed"] += 1
                    self._log_decision("REPLACED (Duplicate)", last_kept, current, f"SSIM {similarity:.3f} + Subset Verified")
                else:
                    # High similarity, BUT content might be lost (e.g. erasing).
                    # OR content changed slightly in a way that isn't a subset.
                    # With SSIM > 0.85, it's very likely just noise, but if _is_strict_subset failed, 
                    # it means pixel loss detected. 
                    # If similarity is SUPER high (>0.98), ignore the subset check (assume noise).
                    if similarity > 0.98:
                         final_frames[-1] = current
                         self.stats["duplicate_removed"] += 1
                         self._log_decision("REPLACED (Duplicate High-Conf)", last_kept, current, f"SSIM {similarity:.3f}")
                    else:
                        final_frames.append(current)
                        self._log_decision("KEPT (Ambiguous)", last_kept, current, f"SSIM {similarity:.3f} but not subset ({reason})")
            else:
                final_frames.append(current)
                self._log_decision("KEPT (Different)", last_kept, current, f"SSIM {similarity:.3f}")
                
        return final_frames

    def _edge_based_similarity(self, img1, img2):
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        edges1 = cv2.Canny(gray1, self.config["edge_threshold"], 150)
        edges2 = cv2.Canny(gray2, self.config["edge_threshold"], 150)
        score, _ = ssim(edges1, edges2, full=True)
        return score

    def _calculate_ssim(self, img1, img2):
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        score, _ = ssim(gray1, gray2, full=True)
        return score

    # ---------------------- ORIGINAL PHASE 2 FUNCTIONS ----------------------
    def _is_strict_subset(self, older, newer):
        gray_old = cv2.cvtColor(older['img'], cv2.COLOR_BGR2GRAY)
        gray_new = cv2.cvtColor(newer['img'], cv2.COLOR_BGR2GRAY)
        
        score, _ = ssim(gray_old, gray_new, full=True)
        
        if score < self.config["min_ssim_similarity"]: 
            return False, f"Low SSIM {score:.2f}"
            
        old_content = self._get_content_mask(gray_old)
        new_content = self._get_content_mask(gray_new)
        
        old_px = np.count_nonzero(old_content)
        new_px = np.count_nonzero(new_content)
        
        increase_ratio = (new_px - old_px) / (old_px + 1)
        
        if increase_ratio < self.config["min_content_increase"] - 0.05: 
            return False, f"Newer has less content {increase_ratio*100:.1f}%"
            
        kernel = np.ones((3,3), np.uint8)
        new_dilated = cv2.dilate(new_content, kernel, iterations=1)
        
        lost_content_map = cv2.bitwise_and(old_content, cv2.bitwise_not(new_dilated))
        loss_ratio = np.count_nonzero(lost_content_map) / (old_px + 1)
        
        if loss_ratio > self.config["max_content_loss"]: 
            return False, f"Content loss {loss_ratio*100:.1f}%"
            
        return True, f"Subset SSIM {score:.2f} Loss {loss_ratio*100:.1f}%"

    def _get_content_mask(self, gray_img):
        edges = cv2.Canny(gray_img, self.config["edge_threshold"], 150)
        _, thresh = cv2.threshold(gray_img, self.config["background_threshold"], 255, cv2.THRESH_BINARY)
        return cv2.bitwise_or(edges, thresh)

    def _group_frames(self, frames):
        if not frames: return []
        groups = []
        current = [0]
        for i in range(1, len(frames)):
            gap = frames[i]['time'] - frames[i-1]['time']
            if gap > self.config["max_group_gap_seconds"]:
                groups.append(current)
                current = []
            current.append(i)
        if current: groups.append(current)
        return groups

    def _load_frames(self, input_path):
        files = sorted(list(input_path.glob("frame_*.jpg")))
        frames = []
        
        # Helper: load timestamp report if exists
        report_path = input_path / "selection_report.txt"
        timestamps = {} 
        if report_path.exists():
            with open(report_path, "r", encoding="utf-8") as f:
                content = f.read()
                matches = re.findall(r"Frame (\d+).*?Timestamp: (\d{2}:\d{2}:\d{2})", content)
                for fid, ts in matches:
                    h, m, s = map(int, ts.split(':'))
                    timestamps[int(fid)] = h*3600 + m*60 + s

        for f in files:
            try: fid = int(f.stem.split("_")[1])
            except: fid = 0
            
            img = cv2.imread(str(f))
            if img is None: continue
            
            time_sec = timestamps.get(fid, fid * 0.5)
            frames.append({"id": fid, "file": f.name, "time": time_sec, "path": f, "img": img})
            
        return frames

    def _save_final_frames(self, frames, output_path):
        for idx, frame in enumerate(frames, 1):
            new_name = f"frame_{idx:04d}.jpg"
            shutil.copy2(frame["path"], output_path / new_name)
            self.stats["kept_files"].append(new_name)

    def _log_decision(self, action, older, newer, reason):
        self.report_log.append(f"[{action}] Old: {older['file']} -> New: {newer['file']} | {reason}")

    def _generate_report(self, output_path, original_frames):
        report_file = output_path / "consolidation_report.txt"
        with open(report_file, "w", encoding="utf-8") as f:
            f.write("ENHANCED CONSOLIDATION REPORT (2-Layer)\n========================================\n\n")
            f.write(f"Original Frames:     {self.stats['total_original']}\n")
            f.write(f"Subset Removed:      {self.stats['redundant_removed']}\n")
            f.write(f"Duplicate Removed:   {self.stats['duplicate_removed']}\n")
            f.write(f"Final Unique Frames: {self.stats['final_count']}\n")
            f.write(f"Total Reduction:     {self.stats['total_original'] - self.stats['final_count']}\n\n")
            f.write("CONFIGURATION:\n")
            for k, v in self.config.items(): 
                f.write(f"  {k}: {v}\n")
            f.write("\nDETAILED DECISIONS:\n")
            for line in self.report_log: 
                f.write(line + "\n")

# ---------------------- ENTRY POINT ----------------------
if __name__ == "__main__":
    import sys
    
    print()
    print("SCREENSHOT CONSOLIDATOR - PHASE 2 ENHANCED")
    print("==========================================")
    
    if len(sys.argv) > 1:
        input_dir = sys.argv[1]
        consolidator = ScreenshotConsolidator()
        consolidator.consolidate(input_dir)
    else:
        print("Usage: python screenshot_consolidator.py <path_to_screenshots_smart>")
