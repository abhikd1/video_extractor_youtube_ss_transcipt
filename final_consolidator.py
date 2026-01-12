"""
PHASE 2 - FINAL CONSOLIDATION (SIMPLIFIED)
===========================================

CRITICAL: This ONLY runs AFTER Phase 1.5 (Temporal Slide Engine).

INPUT:  50-120 semantic slides from Phase 1.5
OUTPUT: 10-30 final slides (typical for 20-60 min lecture)

PURPOSE:
- Optional loose SSIM (0.65-0.75) as SECONDARY signal only
- Final semantic merge
- Subset pruning
- Last-pass cleanup

NO PRIMARY LOGIC HERE. Phase 1.5 does the heavy lifting.
"""

import cv2
import numpy as np
from pathlib import Path
from skimage.metrics import structural_similarity as ssim
import shutil
import re


class FinalConsolidator:
    """
    Phase 2 - Final Consolidation
    
    Runs AFTER Phase 1.5 to perform final cleanup.
    Uses SSIM as SECONDARY signal only.
    """
    
    def __init__(self, config=None):
        self.config = config or {
            "ssim_threshold": 0.70,           # Loose SSIM (secondary signal)
            "min_content_increase": 0.03,     # 3% content increase
            "max_content_loss": 0.01,         # 1% loss tolerance
            "temporal_gap_seconds": 10.0,     # Temporal grouping
        }
        
        self.stats = {
            "input_slides": 0,
            "output_slides": 0,
            "ssim_merges": 0,
            "subset_merges": 0,
        }
        
        self.decision_log = []
    
    def process(self, input_dir):
        """
        Main processing pipeline.
        
        Args:
            input_dir: Path to Phase 1.5 output (screenshots_smart_semantic)
        
        Returns:
            dict: Processing results
        """
        input_path = Path(input_dir)
        output_path = input_path.parent / "screenshots_final"
        
        if not input_path.exists():
            print(f"[ERROR] Input directory not found: {input_path}")
            return None
        
        # Clean start
        if output_path.exists():
            shutil.rmtree(output_path)
        output_path.mkdir(parents=True)
        
        print(f"\n{'='*70}")
        print(f"PHASE 2 - FINAL CONSOLIDATION")
        print(f"{'='*70}")
        print(f"Input:  {input_path}")
        print(f"Output: {output_path}")
        print(f"")
        
        # Load slides
        slides = self._load_slides(input_path)
        self.stats["input_slides"] = len(slides)
        print(f"[1/2] Loaded {len(slides)} semantic slides")
        
        if len(slides) == 0:
            print("[ERROR] No slides found")
            return None
        
        # Final merge pass
        print(f"[2/2] Final merge pass...")
        final_slides = self._final_merge(slides)
        self.stats["output_slides"] = len(final_slides)
        
        # Save results
        self._save_final_slides(final_slides, output_path)
        self._generate_report(output_path)
        
        print(f"\n{'='*70}")
        print(f"PHASE 2 COMPLETE")
        print(f"{'='*70}")
        print(f"Input slides:    {self.stats['input_slides']}")
        print(f"Output slides:   {self.stats['output_slides']}")
        print(f"Reduction:       {self.stats['input_slides'] - self.stats['output_slides']} slides merged")
        print(f"SSIM merges:     {self.stats['ssim_merges']}")
        print(f"Subset merges:   {self.stats['subset_merges']}")
        print(f"")
        
        # VALIDATION CHECK
        if self.stats['output_slides'] > 40:
            print(f"⚠️  WARNING: Output > 40 slides for typical lecture. Review recommended.")
        
        return {
            "stats": self.stats,
            "output_dir": str(output_path)
        }
    
    def _load_slides(self, input_path):
        """Load slides from Phase 1.5 output."""
        files = sorted(list(input_path.glob("slide_*.jpg")))
        
        slides = []
        for idx, f in enumerate(files):
            img = cv2.imread(str(f))
            if img is None:
                continue
            
            slides.append({
                "id": idx + 1,
                "path": f,
                "img": img,
                "timestamp": idx * 10.0,  # Approximate (not critical in Phase 2)
            })
        
        return slides
    
    def _final_merge(self, slides):
        """
        Final merge pass using SSIM as SECONDARY signal.
        
        Logic:
        - Compare consecutive slides
        - If SSIM > threshold AND subset verified: merge
        - Otherwise: keep both
        """
        if len(slides) <= 1:
            return slides
        
        final_slides = [slides[0]]
        
        for i in range(1, len(slides)):
            current = slides[i]
            last_kept = final_slides[-1]
            
            # Calculate SSIM (secondary signal)
            similarity = self._calculate_ssim(last_kept["img"], current["img"])
            
            if similarity >= self.config["ssim_threshold"]:
                # High similarity - check if subset
                is_subset, reason = self._is_subset(last_kept, current)
                
                if is_subset:
                    # Safe to merge - keep later slide
                    final_slides[-1] = current
                    self.stats["subset_merges"] += 1
                    self._log_decision(
                        "SUBSET_MERGE",
                        last_kept,
                        current,
                        f"SSIM {similarity:.3f}, {reason}"
                    )
                else:
                    # High SSIM but not subset - keep both (safety)
                    final_slides.append(current)
                    self._log_decision(
                        "KEEP_BOTH",
                        last_kept,
                        current,
                        f"SSIM {similarity:.3f}, but {reason}"
                    )
            else:
                # Different slides
                final_slides.append(current)
                self._log_decision(
                    "DIFFERENT",
                    last_kept,
                    current,
                    f"SSIM {similarity:.3f} (below threshold)"
                )
        
        return final_slides
    
    def _calculate_ssim(self, img1, img2):
        """Calculate SSIM between two images."""
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        score, _ = ssim(gray1, gray2, full=True)
        return score
    
    def _is_subset(self, older, newer):
        """
        Check if older slide is a strict subset of newer slide.
        
        Returns:
            (is_subset, reason)
        """
        gray_old = cv2.cvtColor(older["img"], cv2.COLOR_BGR2GRAY)
        gray_new = cv2.cvtColor(newer["img"], cv2.COLOR_BGR2GRAY)
        
        # Get content masks
        old_content = self._get_content_mask(gray_old)
        new_content = self._get_content_mask(gray_new)
        
        old_px = np.count_nonzero(old_content)
        new_px = np.count_nonzero(new_content)
        
        # Check content increase
        increase_ratio = (new_px - old_px) / max(old_px, 1)
        
        if increase_ratio < -self.config["max_content_loss"]:
            return False, f"Content loss {abs(increase_ratio)*100:.1f}%"
        
        # Check if old content is preserved in new
        kernel = np.ones((3, 3), np.uint8)
        new_dilated = cv2.dilate(new_content, kernel, iterations=1)
        
        lost_content = cv2.bitwise_and(old_content, cv2.bitwise_not(new_dilated))
        loss_ratio = np.count_nonzero(lost_content) / max(old_px, 1)
        
        if loss_ratio > self.config["max_content_loss"]:
            return False, f"Content not preserved ({loss_ratio*100:.1f}% lost)"
        
        return True, f"Subset verified (growth {increase_ratio*100:.1f}%)"
    
    def _get_content_mask(self, gray_img):
        """Extract content mask from grayscale image."""
        # Edge detection
        edges = cv2.Canny(gray_img, 50, 150)
        
        # Threshold for text/content
        _, thresh = cv2.threshold(gray_img, 30, 255, cv2.THRESH_BINARY)
        
        # Combine
        content = cv2.bitwise_or(edges, thresh)
        
        return content
    
    def _log_decision(self, action, old_slide, new_slide, reason):
        """Log decision for debugging."""
        self.decision_log.append({
            "action": action,
            "old_id": old_slide["id"],
            "new_id": new_slide["id"],
            "reason": reason
        })
    
    def _save_final_slides(self, slides, output_path):
        """Save final slides to output directory."""
        for idx, slide in enumerate(slides, 1):
            new_name = f"final_{idx:04d}.jpg"
            shutil.copy2(slide["path"], output_path / new_name)
    
    def _generate_report(self, output_path):
        """Generate human-readable report."""
        report_path = output_path / "final_report.txt"
        
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("="*70 + "\n")
            f.write("PHASE 2 - FINAL CONSOLIDATION REPORT\n")
            f.write("="*70 + "\n\n")
            
            f.write("STATISTICS:\n")
            f.write(f"  Input slides:    {self.stats['input_slides']}\n")
            f.write(f"  Output slides:   {self.stats['output_slides']}\n")
            f.write(f"  Reduction:       {self.stats['input_slides'] - self.stats['output_slides']} slides\n")
            f.write(f"  SSIM merges:     {self.stats['ssim_merges']}\n")
            f.write(f"  Subset merges:   {self.stats['subset_merges']}\n\n")
            
            f.write("CONFIGURATION:\n")
            for key, value in self.config.items():
                f.write(f"  {key}: {value}\n")
            f.write("\n")
            
            f.write("DECISION LOG:\n")
            f.write("-"*70 + "\n")
            for entry in self.decision_log:
                f.write(
                    f"[{entry['action']}] "
                    f"Slide {entry['old_id']} -> Slide {entry['new_id']} | "
                    f"{entry['reason']}\n"
                )
        
        print(f"Report saved: {report_path}")


# ---------------------- ENTRY POINT ----------------------
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        input_dir = sys.argv[1]
        consolidator = FinalConsolidator()
        consolidator.process(input_dir)
    else:
        print("Usage: python final_consolidator.py <path_to_screenshots_smart_semantic>")
        print("")
        print("Example:")
        print("  python final_consolidator.py extracted_videos/VIDEO_ID/screenshots_smart_semantic")
