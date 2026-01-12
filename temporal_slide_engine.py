"""
PHASE 1.5 - TEMPORAL SLIDE STATE ENGINE
========================================

CRITICAL PRINCIPLE:
This is NOT frame deduplication. This is SEMANTIC SLIDE EXTRACTION.
Humans track slides by TEXT PROGRESSION, not pixel similarity.

ARCHITECTURE:
1. TEXT PROGRESSION (PRIMARY SIGNAL) - OCR-based text growth detection
2. TEMPORAL CLUSTERING (MANDATORY) - 5-10 second windows
3. PERCEPTUAL HASH (NOT SSIM) - Ignores cursor/webcam/ticker movement

INPUT:  500-800 frames from Phase 1
OUTPUT: 50-120 semantic slide states (if more → LOGIC IS WRONG)

NO THRESHOLD TUNING ALLOWED.
"""

import cv2
import numpy as np
from pathlib import Path
import json
import re
from collections import defaultdict
import imagehash
from PIL import Image

# OCR Engine (try multiple, fallback gracefully)
try:
    import pytesseract
    OCR_ENGINE = "tesseract"
    print("[OCR] Using Tesseract")
except ImportError:
    try:
        import easyocr
        OCR_READER = easyocr.Reader(['en'], gpu=False)
        OCR_ENGINE = "easyocr"
        print("[OCR] Using EasyOCR")
    except ImportError:
        OCR_ENGINE = None
        print("[WARNING] No OCR engine available. Text progression disabled.")


class SlideState:
    """
    Represents a temporal semantic state of a slide.
    
    Attributes:
        frame_id: Original frame ID
        timestamp: Video timestamp (seconds)
        image_path: Path to image file
        image: OpenCV image (BGR)
        text_signature: Normalized text tokens (set)
        perceptual_hash: pHash for structural comparison
        text_raw: Raw OCR text
    """
    
    def __init__(self, frame_id, timestamp, image_path, image):
        self.frame_id = frame_id
        self.timestamp = timestamp
        self.image_path = image_path
        self.image = image
        self.text_raw = ""
        self.text_signature = set()
        self.perceptual_hash = None
        
    def extract_text(self, ocr_engine):
        """Extract and normalize text from image."""
        if ocr_engine == "tesseract":
            try:
                # Fast, low DPI extraction
                pil_img = Image.fromarray(cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB))
                self.text_raw = pytesseract.image_to_string(pil_img, config='--psm 6')
            except Exception as e:
                print(f"[OCR ERROR] Tesseract failed on {self.image_path.name}: {e}")
                self.text_raw = ""
                
        elif ocr_engine == "easyocr":
            try:
                results = OCR_READER.readtext(self.image, detail=0)
                self.text_raw = " ".join(results)
            except Exception as e:
                print(f"[OCR ERROR] EasyOCR failed on {self.image_path.name}: {e}")
                self.text_raw = ""
        else:
            self.text_raw = ""
        
        # Normalize text into signature (set of tokens)
        self.text_signature = self._normalize_text(self.text_raw)
    
    def _normalize_text(self, text):
        """
        Normalize text to canonical form for comparison.
        
        Rules:
        - Lowercase
        - Remove punctuation
        - Collapse whitespace
        - Split into tokens
        - Return as set (order-independent)
        """
        if not text:
            return set()
        
        # Lowercase
        text = text.lower()
        
        # Remove punctuation (keep alphanumeric and spaces)
        text = re.sub(r'[^a-z0-9\s]', '', text)
        
        # Collapse whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Split into tokens
        tokens = text.split()
        
        # Filter out very short tokens (likely noise)
        tokens = [t for t in tokens if len(t) >= 2]
        
        return set(tokens)
    
    def compute_perceptual_hash(self):
        """Compute perceptual hash (pHash) for structural comparison."""
        try:
            pil_img = Image.fromarray(cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB))
            self.perceptual_hash = imagehash.phash(pil_img, hash_size=16)
        except Exception as e:
            print(f"[HASH ERROR] Failed on {self.image_path.name}: {e}")
            self.perceptual_hash = None
    
    def text_grows_from(self, older_state):
        """
        Check if this slide's text is a SUPERSET of older slide's text.
        
        Returns:
            (is_superset, growth_ratio)
        """
        if not self.text_signature and not older_state.text_signature:
            return False, 0.0
        
        if not older_state.text_signature:
            return True, 1.0  # New text appeared
        
        if not self.text_signature:
            return False, -1.0  # Text disappeared
        
        # Check if newer contains all tokens from older
        is_superset = older_state.text_signature.issubset(self.text_signature)
        
        # Calculate growth ratio
        new_tokens = len(self.text_signature - older_state.text_signature)
        old_tokens = len(older_state.text_signature)
        growth_ratio = new_tokens / max(old_tokens, 1)
        
        return is_superset, growth_ratio
    
    def hash_distance(self, other_state):
        """
        Calculate perceptual hash distance.
        
        Returns:
            int: Hamming distance (0 = identical, higher = more different)
        """
        if self.perceptual_hash is None or other_state.perceptual_hash is None:
            return 999  # Unknown, assume different
        
        return self.perceptual_hash - other_state.perceptual_hash
    
    def __repr__(self):
        return f"SlideState(id={self.frame_id}, t={self.timestamp:.1f}s, tokens={len(self.text_signature)})"


class TemporalSlideEngine:
    """
    Phase 1.5 - Temporal Slide State Engine
    
    Converts frames into semantic slide states using:
    1. TEXT PROGRESSION (primary)
    2. TEMPORAL CLUSTERING (mandatory)
    3. PERCEPTUAL HASH (not SSIM)
    """
    
    def __init__(self, config=None):
        self.config = config or {
            "cluster_gap_seconds": 7.0,      # Temporal cluster window
            "hash_similarity_threshold": 6,   # pHash distance (0-64, lower = more similar)
            "text_growth_min_ratio": 0.1,    # Minimum 10% text growth to consider progression
            "enable_ocr": True,               # Enable text-based logic
        }
        
        self.stats = {
            "input_frames": 0,
            "output_slides": 0,
            "text_merges": 0,
            "hash_merges": 0,
            "temporal_breaks": 0,
        }
        
        self.decision_log = []
    
    def process(self, input_dir):
        """
        Main processing pipeline.
        
        Args:
            input_dir: Path to Phase 1 output (screenshots_smart)
        
        Returns:
            dict: Processing results with output path and stats
        """
        input_path = Path(input_dir)
        output_path = input_path.parent / (input_path.name + "_semantic")
        
        if not input_path.exists():
            print(f"[ERROR] Input directory not found: {input_path}")
            return None
        
        # Clean start
        if output_path.exists():
            import shutil
            shutil.rmtree(output_path)
        output_path.mkdir(parents=True)
        
        print(f"\n{'='*70}")
        print(f"PHASE 1.5 - TEMPORAL SLIDE STATE ENGINE")
        print(f"{'='*70}")
        print(f"Input:  {input_path}")
        print(f"Output: {output_path}")
        print(f"")
        
        # Step 1: Load frames and create SlideStates
        slide_states = self._load_slide_states(input_path)
        self.stats["input_frames"] = len(slide_states)
        print(f"[1/4] Loaded {len(slide_states)} frames")
        
        if len(slide_states) == 0:
            print("[ERROR] No frames found")
            return None
        
        # Step 2: Extract text signatures (if OCR enabled)
        if self.config["enable_ocr"] and OCR_ENGINE:
            print(f"[2/4] Extracting text signatures (OCR: {OCR_ENGINE})...")
            for i, state in enumerate(slide_states, 1):
                state.extract_text(OCR_ENGINE)
                if i % 50 == 0:
                    print(f"      Progress: {i}/{len(slide_states)}")
        else:
            print(f"[2/4] OCR disabled, skipping text extraction")
        
        # Step 3: Compute perceptual hashes
        print(f"[3/4] Computing perceptual hashes...")
        for i, state in enumerate(slide_states, 1):
            state.compute_perceptual_hash()
            if i % 50 == 0:
                print(f"      Progress: {i}/{len(slide_states)}")
        
        # Step 4: Temporal clustering and slide resolution
        print(f"[4/4] Resolving semantic slide states...")
        final_slides = self._resolve_slide_states(slide_states)
        self.stats["output_slides"] = len(final_slides)
        
        # Save results
        self._save_final_slides(final_slides, output_path)
        self._generate_report(output_path)
        
        print(f"\n{'='*70}")
        print(f"PHASE 1.5 COMPLETE")
        print(f"{'='*70}")
        print(f"Input frames:    {self.stats['input_frames']}")
        print(f"Output slides:   {self.stats['output_slides']}")
        print(f"Reduction:       {self.stats['input_frames'] - self.stats['output_slides']} frames removed")
        print(f"Text merges:     {self.stats['text_merges']}")
        print(f"Hash merges:     {self.stats['hash_merges']}")
        print(f"Temporal breaks: {self.stats['temporal_breaks']}")
        print(f"")
        
        # VALIDATION CHECK
        if self.stats['output_slides'] > 120:
            print(f"[WARNING] Output > 120 slides. Logic may need review.")
        
        return {
            "stats": self.stats,
            "output_dir": str(output_path)
        }
    
    def _load_slide_states(self, input_path):
        """Load frames and create SlideState objects."""
        files = sorted(list(input_path.glob("frame_*.jpg")))
        
        # Load timestamps from report
        timestamps = self._load_timestamps(input_path)
        
        slide_states = []
        for f in files:
            try:
                fid = int(f.stem.split("_")[1])
            except:
                fid = 0
            
            img = cv2.imread(str(f))
            if img is None:
                continue
            
            timestamp = timestamps.get(fid, fid * 0.5)
            state = SlideState(fid, timestamp, f, img)
            slide_states.append(state)
        
        # Sort by timestamp
        slide_states.sort(key=lambda s: s.timestamp)
        
        return slide_states
    
    def _load_timestamps(self, input_path):
        """Load timestamps from selection_report.txt."""
        report_path = input_path / "selection_report.txt"
        timestamps = {}
        
        if report_path.exists():
            with open(report_path, "r", encoding="utf-8") as f:
                content = f.read()
                matches = re.findall(r"Frame (\d+).*?Timestamp: (\d{2}:\d{2}:\d{2})", content)
                for fid, ts in matches:
                    h, m, s = map(int, ts.split(':'))
                    timestamps[int(fid)] = h*3600 + m*60 + s
        
        return timestamps
    
    def _resolve_slide_states(self, slide_states):
        """
        Core logic: Resolve slide states using temporal clustering and decision signals.
        
        DECISION SIGNAL PRIORITY (ORDER IS LAW):
        1. TEXT PROGRESSION (primary)
        2. TEMPORAL CLUSTERING (mandatory)
        3. PERCEPTUAL HASH (not SSIM)
        """
        if not slide_states:
            return []
        
        # Create temporal clusters
        clusters = self._create_temporal_clusters(slide_states)
        
        print(f"      Created {len(clusters)} temporal clusters")
        
        # Resolve each cluster to a single slide (or multiple if needed)
        final_slides = []
        
        for cluster_idx, cluster in enumerate(clusters, 1):
            resolved = self._resolve_cluster(cluster)
            final_slides.extend(resolved)
            
            if cluster_idx % 10 == 0:
                print(f"      Processed {cluster_idx}/{len(clusters)} clusters")
        
        return final_slides
    
    def _create_temporal_clusters(self, slide_states):
        """
        Group slides into temporal clusters.
        
        Rule: If timestamp gap > CLUSTER_GAP, start new cluster.
        """
        if not slide_states:
            return []
        
        clusters = []
        current_cluster = [slide_states[0]]
        
        for i in range(1, len(slide_states)):
            prev_state = slide_states[i-1]
            curr_state = slide_states[i]
            
            time_gap = curr_state.timestamp - prev_state.timestamp
            
            if time_gap > self.config["cluster_gap_seconds"]:
                # Hard temporal break - start new cluster
                clusters.append(current_cluster)
                current_cluster = [curr_state]
                self.stats["temporal_breaks"] += 1
            else:
                current_cluster.append(curr_state)
        
        # Add final cluster
        if current_cluster:
            clusters.append(current_cluster)
        
        return clusters
    
    def _resolve_cluster(self, cluster):
        """
        Resolve a temporal cluster to final slide state(s).
        
        SLIDE STATE RESOLUTION LOGIC:
        - If text grows: keep newer frame
        - Elif hash similar: keep sharper or later frame
        - Else: new slide
        """
        if len(cluster) == 1:
            return cluster
        
        # Start with first frame
        final_slides = [cluster[0]]
        
        for i in range(1, len(cluster)):
            current = cluster[i]
            last_kept = final_slides[-1]
            
            # SIGNAL 1: TEXT PROGRESSION (PRIMARY)
            if self.config["enable_ocr"] and OCR_ENGINE:
                is_superset, growth_ratio = current.text_grows_from(last_kept)
                
                if is_superset and growth_ratio > self.config["text_growth_min_ratio"]:
                    # Text is growing - this is progressive build
                    # Replace last_kept with current (keep final state)
                    final_slides[-1] = current
                    self.stats["text_merges"] += 1
                    self._log_decision(
                        "TEXT_MERGE",
                        last_kept,
                        current,
                        f"Text grew by {growth_ratio*100:.1f}% (superset)"
                    )
                    continue
                
                # Check for text loss (content was erased)
                if growth_ratio < -0.2:  # 20% text loss
                    # Significant text disappeared - this is a new slide
                    final_slides.append(current)
                    self._log_decision(
                        "NEW_SLIDE",
                        last_kept,
                        current,
                        f"Text loss detected ({growth_ratio*100:.1f}%)"
                    )
                    continue
            
            # SIGNAL 2: PERCEPTUAL HASH
            hash_dist = current.hash_distance(last_kept)
            
            if hash_dist <= self.config["hash_similarity_threshold"]:
                # Structurally similar - likely same slide
                # Keep later frame (more complete)
                final_slides[-1] = current
                self.stats["hash_merges"] += 1
                self._log_decision(
                    "HASH_MERGE",
                    last_kept,
                    current,
                    f"Hash distance: {hash_dist} (similar)"
                )
                continue
            
            # SIGNAL 3: DIFFERENT SLIDE
            final_slides.append(current)
            self._log_decision(
                "NEW_SLIDE",
                last_kept,
                current,
                f"Hash distance: {hash_dist} (different)"
            )
        
        return final_slides
    
    def _log_decision(self, action, old_state, new_state, reason):
        """Log decision for debugging."""
        self.decision_log.append({
            "action": action,
            "old_frame": old_state.frame_id,
            "old_time": old_state.timestamp,
            "new_frame": new_state.frame_id,
            "new_time": new_state.timestamp,
            "reason": reason
        })
    
    def _save_final_slides(self, slide_states, output_path):
        """Save final slide states to output directory."""
        import shutil
        
        for idx, state in enumerate(slide_states, 1):
            new_name = f"slide_{idx:04d}.jpg"
            shutil.copy2(state.image_path, output_path / new_name)
    
    def _generate_report(self, output_path):
        """Generate human-readable report."""
        report_path = output_path / "semantic_report.txt"
        
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("="*70 + "\n")
            f.write("PHASE 1.5 - TEMPORAL SLIDE STATE ENGINE REPORT\n")
            f.write("="*70 + "\n\n")
            
            f.write("STATISTICS:\n")
            f.write(f"  Input frames:    {self.stats['input_frames']}\n")
            f.write(f"  Output slides:   {self.stats['output_slides']}\n")
            f.write(f"  Reduction:       {self.stats['input_frames'] - self.stats['output_slides']} frames\n")
            f.write(f"  Text merges:     {self.stats['text_merges']}\n")
            f.write(f"  Hash merges:     {self.stats['hash_merges']}\n")
            f.write(f"  Temporal breaks: {self.stats['temporal_breaks']}\n\n")
            
            f.write("CONFIGURATION:\n")
            for key, value in self.config.items():
                f.write(f"  {key}: {value}\n")
            f.write("\n")
            
            f.write("DECISION LOG:\n")
            f.write("-"*70 + "\n")
            for entry in self.decision_log:
                f.write(
                    f"[{entry['action']}] "
                    f"Frame {entry['old_frame']} ({entry['old_time']:.1f}s) -> "
                    f"Frame {entry['new_frame']} ({entry['new_time']:.1f}s) | "
                    f"{entry['reason']}\n"
                )
        
        print(f"Report saved: {report_path}")


# ---------------------- ENTRY POINT ----------------------
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        input_dir = sys.argv[1]
        engine = TemporalSlideEngine()
        engine.process(input_dir)
    else:
        print("Usage: python temporal_slide_engine.py <path_to_screenshots_smart>")
        print("")
        print("Example:")
        print("  python temporal_slide_engine.py extracted_videos/VIDEO_ID/screenshots_smart")
