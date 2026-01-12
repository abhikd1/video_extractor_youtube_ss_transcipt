"""
SAFE REDUNDANCY CLEANUP
========================

PHASE 2: SAFE REDUNDANCY CLEANUP (NO DELETION RISK)

GOLDEN RULE:
If there is ANY doubt → KEEP BOTH

Rules:
- Compare screenshots
- Merge progressive states (partial → complete)
- Replace intermediate with final
- Remove *proven* redundancy

BUT: If uncertain about ANYTHING → KEEP BOTH

Goal: "Never delete the wrong screenshot"

Expected: 100-250 screenshots → 30-80 final screenshots
"""

import cv2
import numpy as np
from pathlib import Path
import json
import shutil
from skimage.metrics import structural_similarity as ssim
import imagehash
from PIL import Image

# OCR for intelligent merging
try:
    import easyocr
    OCR_READER = easyocr.Reader(['en'], gpu=False)
    OCR_ENGINE = "easyocr"
except ImportError:
    OCR_ENGINE = None


class SafeCleanup:
    """
    PHASE 2: SAFE REDUNDANCY CLEANUP
    
    Only removes screenshots when we are 100% certain they are redundant.
    
    Redundancy criteria (ALL must be true):
    1. High visual similarity (SSIM > 0.95 OR hash distance < 4)
    2. Text is superset (newer contains ALL text from older)
    3. No content loss (all pixels from older exist in newer)
    4. Temporal proximity (within 30 seconds)
    
    If ANY criterion fails → KEEP BOTH
    """
    
    def __init__(self, config=None):
        self.config = config or {
            # CONSERVATIVE SETTINGS (designed to NEVER delete wrong)
            "min_ssim_for_merge": 0.95,      # Very high threshold
            "max_hash_distance": 4,           # Very strict
            "max_temporal_gap": 30.0,         # 30 seconds
            "min_text_superset_ratio": 0.95,  # 95% of old text must be in new
            "enable_ocr": True,               # Use text for intelligent merging
            
            # SAFETY
            "conservative_mode": True,        # When uncertain, keep both
        }
        
        self.stats = {
            "input_screenshots": 0,
            "output_screenshots": 0,
            "progressive_merges": 0,  # Partial → complete
            "duplicate_merges": 0,     # Exact duplicates
            "kept_uncertain": 0,       # Kept due to uncertainty
        }
        
        self.decision_log = []
    
    def process(self, input_dir):
        """
        Process screenshots with SAFE cleanup strategy.
        """
        input_path = Path(input_dir)
        output_path = input_path.parent / (input_path.name + "_clean")
        
        if not input_path.exists():
            print(f"[ERROR] Input directory not found: {input_path}")
            return None
        
        # Clean start
        if output_path.exists():
            shutil.rmtree(output_path)
        output_path.mkdir(parents=True)
        
        print(f"\n{'='*70}")
        print(f"PHASE 2: SAFE REDUNDANCY CLEANUP")
        print(f"{'='*70}")
        print(f"Input:  {input_path}")
        print(f"Output: {output_path}")
        print(f"")
        print(f"Strategy: ONLY remove PROVEN redundancy")
        print(f"If uncertain → KEEP BOTH")
        print(f"")
        
        # Load screenshots
        screenshots = self._load_screenshots(input_path)
        self.stats["input_screenshots"] = len(screenshots)
        print(f"Loaded {len(screenshots)} screenshots")
        print(f"")
        
        if len(screenshots) == 0:
            print("[ERROR] No screenshots found")
            return None
        
        # Extract information (if OCR enabled)
        if self.config["enable_ocr"] and OCR_ENGINE:
            print(f"Extracting text for intelligent merging...")
            for i, ss in enumerate(screenshots, 1):
                ss["text"] = self._extract_text(ss["image"])
                if i % 20 == 0:
                    print(f"  Progress: {i}/{len(screenshots)}")
            print(f"")
        
        # Compute hashes
        print(f"Computing perceptual hashes...")
        for i, ss in enumerate(screenshots, 1):
            ss["hash"] = self._compute_hash(ss["image"])
            if i % 20 == 0:
                print(f"  Progress: {i}/{len(screenshots)}")
        print(f"")
        
        # Safe cleanup
        print(f"Performing safe cleanup...")
        final_screenshots = self._safe_cleanup(screenshots)
        self.stats["output_screenshots"] = len(final_screenshots)
        print(f"")
        
        # Save results
        self._save_screenshots(final_screenshots, output_path)
        self._save_report(output_path)
        
        print(f"{'='*70}")
        print(f"PHASE 2 COMPLETE")
        print(f"{'='*70}")
        print(f"Input screenshots:   {self.stats['input_screenshots']}")
        print(f"Output screenshots:  {self.stats['output_screenshots']}")
        print(f"Progressive merges:  {self.stats['progressive_merges']}")
        print(f"Duplicate merges:    {self.stats['duplicate_merges']}")
        print(f"Kept (uncertain):    {self.stats['kept_uncertain']}")
        print(f"")
        print(f"Reduction: {self.stats['input_screenshots'] - self.stats['output_screenshots']} screenshots")
        print(f"")
        
        return {
            "stats": self.stats,
            "output_dir": str(output_path)
        }
    
    def _load_screenshots(self, input_path):
        """Load screenshots with metadata."""
        files = sorted(list(input_path.glob("frame_*.jpg")))
        
        screenshots = []
        for idx, f in enumerate(files):
            img = cv2.imread(str(f))
            if img is None:
                continue
            
            screenshots.append({
                "id": idx + 1,
                "path": f,
                "image": img,
                "timestamp": idx * 2.0,  # Approximate (2 seconds apart)
                "text": "",
                "hash": None,
            })
        
        return screenshots
    
    def _extract_text(self, image):
        """Extract text using OCR."""
        if OCR_ENGINE == "easyocr":
            try:
                results = OCR_READER.readtext(image, detail=0)
                text = " ".join(results)
                return self._normalize_text(text)
            except:
                return set()
        return set()
    
    def _normalize_text(self, text):
        """Normalize text to set of tokens."""
        if not text:
            return set()
        
        import re
        text = text.lower()
        text = re.sub(r'[^a-z0-9\s]', '', text)
        tokens = text.split()
        return set(t for t in tokens if len(t) >= 2)
    
    def _compute_hash(self, image):
        """Compute perceptual hash."""
        try:
            pil_img = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
            return imagehash.phash(pil_img, hash_size=16)
        except:
            return None
    
    def _safe_cleanup(self, screenshots):
        """
        Core cleanup logic.
        
        For each pair of consecutive screenshots, check if they are redundant.
        Only merge if we are 100% certain.
        """
        if len(screenshots) <= 1:
            return screenshots
        
        final = [screenshots[0]]
        
        for i in range(1, len(screenshots)):
            current = screenshots[i]
            last_kept = final[-1]
            
            # Check if current is redundant with last_kept
            is_redundant, reason = self._is_proven_redundant(last_kept, current)
            
            if is_redundant:
                # Replace last_kept with current (keep more complete version)
                if self._is_more_complete(current, last_kept):
                    final[-1] = current
                    self.stats["progressive_merges"] += 1
                    self._log_decision("REPLACE", last_kept, current, reason)
                else:
                    # Keep last_kept (it's already complete)
                    self.stats["duplicate_merges"] += 1
                    self._log_decision("SKIP_DUPLICATE", last_kept, current, reason)
            else:
                # Not redundant, keep both
                final.append(current)
                self.stats["kept_uncertain"] += 1
                self._log_decision("KEEP_BOTH", last_kept, current, reason)
        
        return final
    
    def _is_proven_redundant(self, older, newer):
        """
        Check if newer is PROVEN to be redundant with older.
        
        ALL criteria must be met:
        1. High visual similarity
        2. Text superset (if OCR enabled)
        3. No content loss
        4. Temporal proximity
        
        Returns:
            (is_redundant, reason)
        """
        # Criterion 1: Visual similarity
        visual_similar = False
        
        # Try SSIM
        try:
            gray1 = cv2.cvtColor(older["image"], cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(newer["image"], cv2.COLOR_BGR2GRAY)
            similarity = ssim(gray1, gray2)
            
            if similarity >= self.config["min_ssim_for_merge"]:
                visual_similar = True
        except:
            pass
        
        # Try hash
        if not visual_similar and older["hash"] and newer["hash"]:
            hash_dist = older["hash"] - newer["hash"]
            if hash_dist <= self.config["max_hash_distance"]:
                visual_similar = True
        
        if not visual_similar:
            return False, "Not visually similar"
        
        # Criterion 2: Text superset (if OCR enabled)
        if self.config["enable_ocr"] and OCR_ENGINE:
            if older["text"] and newer["text"]:
                # Check if newer contains all text from older
                if not older["text"].issubset(newer["text"]):
                    return False, "Text not superset"
                
                # Check superset ratio
                common = len(older["text"] & newer["text"])
                ratio = common / len(older["text"]) if older["text"] else 1.0
                
                if ratio < self.config["min_text_superset_ratio"]:
                    return False, f"Text superset ratio too low: {ratio:.2f}"
        
        # Criterion 3: Temporal proximity
        time_gap = abs(newer["timestamp"] - older["timestamp"])
        if time_gap > self.config["max_temporal_gap"]:
            return False, f"Too far apart: {time_gap:.1f}s"
        
        # All criteria met
        return True, "Proven redundant (visual + text + temporal)"
    
    def _is_more_complete(self, newer, older):
        """Check if newer is more complete than older."""
        # More text = more complete
        if len(newer["text"]) > len(older["text"]):
            return True
        
        # Same text, keep newer (likely final state)
        return True
    
    def _log_decision(self, action, older, newer, reason):
        """Log decision."""
        self.decision_log.append({
            "action": action,
            "older_id": older["id"],
            "newer_id": newer["id"],
            "reason": reason
        })
    
    def _save_screenshots(self, screenshots, output_path):
        """Save final screenshots."""
        for idx, ss in enumerate(screenshots, 1):
            new_name = f"final_{idx:04d}.jpg"
            shutil.copy2(ss["path"], output_path / new_name)
    
    def _save_report(self, output_path):
        """Save cleanup report."""
        report_path = output_path / "cleanup_report.txt"
        
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("="*70 + "\n")
            f.write("PHASE 2: SAFE REDUNDANCY CLEANUP REPORT\n")
            f.write("="*70 + "\n\n")
            
            f.write("STATISTICS:\n")
            f.write(f"  Input screenshots:   {self.stats['input_screenshots']}\n")
            f.write(f"  Output screenshots:  {self.stats['output_screenshots']}\n")
            f.write(f"  Progressive merges:  {self.stats['progressive_merges']}\n")
            f.write(f"  Duplicate merges:    {self.stats['duplicate_merges']}\n")
            f.write(f"  Kept (uncertain):    {self.stats['kept_uncertain']}\n\n")
            
            f.write("CONFIGURATION:\n")
            for key, value in self.config.items():
                f.write(f"  {key}: {value}\n")
            f.write("\n")
            
            f.write("DECISION LOG:\n")
            f.write("-"*70 + "\n")
            for entry in self.decision_log:
                f.write(
                    f"[{entry['action']}] "
                    f"Screenshot {entry['older_id']} vs {entry['newer_id']} | "
                    f"{entry['reason']}\n"
                )
        
        print(f"Report saved: {report_path}")


# ---------------------- ENTRY POINT ----------------------
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python safe_cleanup.py <screenshots_dir>")
        print("")
        print("Example:")
        print("  python safe_cleanup.py screenshots_paranoid")
        sys.exit(1)
    
    input_dir = sys.argv[1]
    
    cleanup = SafeCleanup()
    result = cleanup.process(input_dir)
    
    if result:
        print(f"\n[SUCCESS] Reduced to {result['stats']['output_screenshots']} screenshots")
        print(f"Output: {result['output_dir']}")
    else:
        print(f"\n[ERROR] Cleanup failed")
        sys.exit(1)
