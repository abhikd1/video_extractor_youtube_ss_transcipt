"""
HUMAN SCREENSHOT TAKER - INFORMATION STATE ENGINE
==================================================

PHILOSOPHY:
You are a human student watching an educational video.
Your ONLY responsibility is to decide when to take a screenshot.

CORE PRINCIPLE:
A human does NOT think: "Is this image similar?"
A human thinks: "Do I already HAVE this information, or is this NEW or MORE COMPLETE?"

ZERO-LOSS RULE:
If uncertain → KEEP IT
Redundancy can be cleaned later. Lost information can NEVER be recovered.

DECISION LOGIC:
1. Does this frame contain ANY information not already saved? → SAVE
2. Is this frame MORE COMPLETE than a previously saved one? → REPLACE
3. Is this frame only noise (cursor, ticker, animation)? → IGNORE

VALIDATION:
"If I studied ONLY these screenshots for an exam, would I feel something is missing?"
If YES → FAILED
If NO → SUCCEEDED
"""

import cv2
import numpy as np
from pathlib import Path
import json
import re
from collections import defaultdict
import imagehash
from PIL import Image

# OCR Engine
try:
    import easyocr
    OCR_READER = easyocr.Reader(['en'], gpu=False)
    OCR_ENGINE = "easyocr"
    print("[OCR] Using EasyOCR")
except ImportError:
    try:
        import pytesseract
        OCR_ENGINE = "tesseract"
        print("[OCR] Using Tesseract")
    except ImportError:
        OCR_ENGINE = None
        print("[WARNING] No OCR engine available. Text-based logic disabled.")


class InformationState:
    """
    Represents an INFORMATION STATE (not a frame).
    
    An information state is:
    "The most complete version of what is being shown right now"
    """
    
    def __init__(self, frame_id, timestamp, image_path, image):
        self.frame_id = frame_id
        self.timestamp = timestamp
        self.image_path = image_path
        self.image = image
        
        # Information content
        self.text_content = set()  # Normalized text tokens
        self.text_raw = ""
        self.visual_hash = None
        self.completeness_score = 0.0
        
        # Metadata
        self.is_noise = False
        self.information_type = "unknown"  # slide, code, diagram, etc.
    
    def extract_information(self, ocr_engine):
        """Extract all information from this state."""
        # 1. Extract text
        self._extract_text(ocr_engine)
        
        # 2. Compute visual hash (for structure, not similarity)
        self._compute_visual_hash()
        
        # 3. Assess completeness
        self._assess_completeness()
        
        # 4. Detect noise
        self._detect_noise()
    
    def _extract_text(self, ocr_engine):
        """Extract and normalize text."""
        if ocr_engine == "easyocr":
            try:
                results = OCR_READER.readtext(self.image, detail=0)
                self.text_raw = " ".join(results)
            except Exception as e:
                self.text_raw = ""
        elif ocr_engine == "tesseract":
            try:
                pil_img = Image.fromarray(cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB))
                self.text_raw = pytesseract.image_to_string(pil_img, config='--psm 6')
            except Exception as e:
                self.text_raw = ""
        else:
            self.text_raw = ""
        
        # Normalize text
        self.text_content = self._normalize_text(self.text_raw)
    
    def _normalize_text(self, text):
        """Normalize text to canonical form."""
        if not text:
            return set()
        
        # Lowercase, remove punctuation, tokenize
        text = text.lower()
        text = re.sub(r'[^a-z0-9\s]', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        tokens = text.split()
        
        # Filter noise tokens
        tokens = [t for t in tokens if len(t) >= 2]
        
        return set(tokens)
    
    def _compute_visual_hash(self):
        """Compute perceptual hash for structural comparison."""
        try:
            pil_img = Image.fromarray(cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB))
            self.visual_hash = imagehash.phash(pil_img, hash_size=16)
        except Exception as e:
            self.visual_hash = None
    
    def _assess_completeness(self):
        """
        Assess how "complete" this information state is.
        
        Heuristics:
        - More text = more complete
        - Ends with punctuation = more complete
        - Has code keywords = potentially complete
        """
        score = 0.0
        
        # Text length
        score += min(len(self.text_content) / 50.0, 1.0) * 0.4
        
        # Sentence endings
        if self.text_raw and self.text_raw.strip()[-1:] in '.!?':
            score += 0.3
        
        # Code completeness (has closing braces, etc.)
        if any(keyword in self.text_raw.lower() for keyword in ['def ', 'class ', 'function', 'return']):
            if '}' in self.text_raw or 'return' in self.text_raw.lower():
                score += 0.3
        
        self.completeness_score = min(score, 1.0)
    
    def _detect_noise(self):
        """
        Detect if this frame is just noise.
        
        Noise indicators:
        - Almost no text
        - Only timestamps
        - Only cursor visible
        """
        # Very little text
        if len(self.text_content) < 3:
            # Check if it's just timestamps (00:00, 01:23, etc.)
            if re.match(r'^\d{1,2}:\d{2}', self.text_raw.strip()):
                self.is_noise = True
                return
        
        # TODO: Add more noise detection heuristics
        self.is_noise = False
    
    def contains_new_information(self, other_state):
        """
        Check if this state contains NEW information not in other_state.
        
        Returns:
            (has_new_info, reason)
        """
        if other_state is None:
            return True, "First state"
        
        # Check text content
        new_tokens = self.text_content - other_state.text_content
        
        if len(new_tokens) > 0:
            # Calculate significance
            significance = len(new_tokens) / max(len(other_state.text_content), 1)
            
            if significance > 0.05:  # 5% new content
                return True, f"{len(new_tokens)} new tokens ({significance*100:.1f}% new)"
        
        # Check visual structure (only if text is similar)
        if self.visual_hash and other_state.visual_hash:
            hash_dist = self.visual_hash - other_state.visual_hash
            
            if hash_dist > 8:  # Significant structural change
                return True, f"Visual structure changed (hash dist: {hash_dist})"
        
        return False, "No new information"
    
    def is_more_complete_than(self, other_state):
        """
        Check if this state is MORE COMPLETE than other_state.
        
        This is the key to replacing intermediate states with final states.
        
        Returns:
            (is_more_complete, reason)
        """
        if other_state is None:
            return False, "No comparison state"
        
        # Text superset check (primary signal)
        if other_state.text_content.issubset(self.text_content):
            growth = len(self.text_content - other_state.text_content)
            
            if growth > 0:
                # Also check completeness score
                if self.completeness_score >= other_state.completeness_score:
                    return True, f"Text grew by {growth} tokens, completeness: {self.completeness_score:.2f}"
        
        # Visual similarity + more content
        if self.visual_hash and other_state.visual_hash:
            hash_dist = self.visual_hash - other_state.visual_hash
            
            if hash_dist <= 6:  # Structurally similar
                if len(self.text_content) > len(other_state.text_content):
                    return True, f"Same structure, more text ({len(self.text_content)} vs {len(other_state.text_content)})"
        
        return False, "Not more complete"
    
    def __repr__(self):
        return f"InfoState(id={self.frame_id}, t={self.timestamp:.1f}s, tokens={len(self.text_content)}, complete={self.completeness_score:.2f})"


class HumanScreenshotTaker:
    """
    Simulates a human student deciding when to take screenshots.
    
    CORE PHILOSOPHY:
    - Think in INFORMATION STATES, not frames
    - Keep the MOST COMPLETE version of each state
    - NEVER miss information
    - NEVER keep redundant screenshots
    """
    
    def __init__(self, config=None):
        self.config = config or {
            "temporal_window_seconds": 10.0,  # How long to consider frames as "same topic"
            "min_new_info_threshold": 0.05,    # 5% new content = new screenshot
            "enable_ocr": True,
            "conservative_mode": True,          # When uncertain, keep it
        }
        
        self.stats = {
            "input_frames": 0,
            "output_screenshots": 0,
            "replaced_incomplete": 0,
            "ignored_noise": 0,
            "kept_new_info": 0,
        }
        
        self.decision_log = []
    
    def process(self, input_dir):
        """
        Main processing pipeline.
        
        Simulates a human watching the video and deciding when to screenshot.
        """
        input_path = Path(input_dir)
        output_path = input_path.parent / "screenshots_human"
        
        if not input_path.exists():
            print(f"[ERROR] Input directory not found: {input_path}")
            return None
        
        # Clean start
        if output_path.exists():
            import shutil
            shutil.rmtree(output_path)
        output_path.mkdir(parents=True)
        
        print(f"\n{'='*70}")
        print(f"HUMAN SCREENSHOT TAKER - INFORMATION STATE ENGINE")
        print(f"{'='*70}")
        print(f"Input:  {input_path}")
        print(f"Output: {output_path}")
        print(f"")
        
        # Step 1: Load frames as information states
        info_states = self._load_information_states(input_path)
        self.stats["input_frames"] = len(info_states)
        print(f"[1/3] Loaded {len(info_states)} frames")
        
        if len(info_states) == 0:
            print("[ERROR] No frames found")
            return None
        
        # Step 2: Extract information from each state
        if self.config["enable_ocr"] and OCR_ENGINE:
            print(f"[2/3] Extracting information (OCR: {OCR_ENGINE})...")
            for i, state in enumerate(info_states, 1):
                state.extract_information(OCR_ENGINE)
                if i % 20 == 0:
                    print(f"      Progress: {i}/{len(info_states)}")
        else:
            print(f"[2/3] OCR disabled, using visual analysis only")
            for state in info_states:
                state.extract_information(None)
        
        # Step 3: Decide which screenshots to keep (HUMAN LOGIC)
        print(f"[3/3] Making human-like screenshot decisions...")
        final_screenshots = self._make_screenshot_decisions(info_states)
        self.stats["output_screenshots"] = len(final_screenshots)
        
        # Save results
        self._save_screenshots(final_screenshots, output_path)
        self._generate_report(output_path)
        
        print(f"\n{'='*70}")
        print(f"HUMAN SCREENSHOT TAKER COMPLETE")
        print(f"{'='*70}")
        print(f"Input frames:        {self.stats['input_frames']}")
        print(f"Output screenshots:  {self.stats['output_screenshots']}")
        print(f"Replaced incomplete: {self.stats['replaced_incomplete']}")
        print(f"Ignored noise:       {self.stats['ignored_noise']}")
        print(f"Kept new info:       {self.stats['kept_new_info']}")
        print(f"")
        
        # VALIDATION
        reduction = (1 - self.stats['output_screenshots'] / self.stats['input_frames']) * 100
        print(f"Reduction: {reduction:.1f}%")
        print(f"")
        print(f"HUMAN VALIDATION:")
        print(f"Ask yourself: 'If I studied ONLY these {self.stats['output_screenshots']} screenshots,")
        print(f"would I feel something is missing?'")
        print(f"")
        print(f"Review: {output_path}")
        print(f"")
        
        return {
            "stats": self.stats,
            "output_dir": str(output_path)
        }
    
    def _load_information_states(self, input_path):
        """Load frames and create InformationState objects."""
        files = sorted(list(input_path.glob("frame_*.jpg")))
        
        # Load timestamps
        timestamps = self._load_timestamps(input_path)
        
        states = []
        for f in files:
            try:
                fid = int(f.stem.split("_")[1])
            except:
                fid = 0
            
            img = cv2.imread(str(f))
            if img is None:
                continue
            
            timestamp = timestamps.get(fid, fid * 0.5)
            state = InformationState(fid, timestamp, f, img)
            states.append(state)
        
        # Sort by timestamp
        states.sort(key=lambda s: s.timestamp)
        
        return states
    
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
    
    def _make_screenshot_decisions(self, info_states):
        """
        Core human decision logic.
        
        For each frame, ask:
        1. Does this contain NEW information?
        2. Is this MORE COMPLETE than what I have?
        3. Is this just NOISE?
        """
        if not info_states:
            return []
        
        screenshots = []
        current_topic_states = []  # States in current temporal window
        
        for i, state in enumerate(info_states):
            # Check if we've moved to a new topic (temporal break)
            if screenshots and (state.timestamp - screenshots[-1].timestamp) > self.config["temporal_window_seconds"]:
                # New topic - clear current topic states
                current_topic_states = []
                self._log_decision("TEMPORAL_BREAK", None, state, f"Gap: {state.timestamp - screenshots[-1].timestamp:.1f}s")
            
            # DECISION 1: Is this noise?
            if state.is_noise:
                self.stats["ignored_noise"] += 1
                self._log_decision("IGNORE_NOISE", screenshots[-1] if screenshots else None, state, "Detected as noise")
                continue
            
            # DECISION 2: Do we have any screenshots yet?
            if not screenshots:
                screenshots.append(state)
                current_topic_states.append(state)
                self.stats["kept_new_info"] += 1
                self._log_decision("FIRST_SCREENSHOT", None, state, "First screenshot")
                continue
            
            # DECISION 3: Does this contain NEW information?
            last_screenshot = screenshots[-1]
            has_new_info, new_info_reason = state.contains_new_information(last_screenshot)
            
            if has_new_info:
                screenshots.append(state)
                current_topic_states.append(state)
                self.stats["kept_new_info"] += 1
                self._log_decision("NEW_INFO", last_screenshot, state, new_info_reason)
                continue
            
            # DECISION 4: Is this MORE COMPLETE than what we have?
            # Check against all states in current topic
            replaced = False
            for j, topic_state in enumerate(current_topic_states):
                is_more_complete, complete_reason = state.is_more_complete_than(topic_state)
                
                if is_more_complete:
                    # Replace the incomplete state with this more complete one
                    idx = screenshots.index(topic_state)
                    screenshots[idx] = state
                    current_topic_states[j] = state
                    self.stats["replaced_incomplete"] += 1
                    self._log_decision("REPLACE_INCOMPLETE", topic_state, state, complete_reason)
                    replaced = True
                    break
            
            if replaced:
                continue
            
            # DECISION 5: Conservative mode - when uncertain, keep it
            if self.config["conservative_mode"]:
                # Check if there's ANY doubt
                if len(state.text_content) > 0:  # Has some content
                    screenshots.append(state)
                    current_topic_states.append(state)
                    self.stats["kept_new_info"] += 1
                    self._log_decision("CONSERVATIVE_KEEP", last_screenshot, state, "Uncertain, keeping for safety")
                else:
                    self._log_decision("SKIP", last_screenshot, state, "No new info, not more complete")
            else:
                self._log_decision("SKIP", last_screenshot, state, "No new info, not more complete")
        
        return screenshots
    
    def _log_decision(self, action, old_state, new_state, reason):
        """Log decision for debugging."""
        self.decision_log.append({
            "action": action,
            "old_frame": old_state.frame_id if old_state else None,
            "old_time": old_state.timestamp if old_state else None,
            "new_frame": new_state.frame_id,
            "new_time": new_state.timestamp,
            "reason": reason
        })
    
    def _save_screenshots(self, screenshots, output_path):
        """Save final screenshots."""
        import shutil
        
        for idx, state in enumerate(screenshots, 1):
            new_name = f"screenshot_{idx:04d}.jpg"
            shutil.copy2(state.image_path, output_path / new_name)
    
    def _generate_report(self, output_path):
        """Generate human-readable report."""
        report_path = output_path / "human_decisions.txt"
        
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("="*70 + "\n")
            f.write("HUMAN SCREENSHOT TAKER - DECISION LOG\n")
            f.write("="*70 + "\n\n")
            
            f.write("STATISTICS:\n")
            f.write(f"  Input frames:        {self.stats['input_frames']}\n")
            f.write(f"  Output screenshots:  {self.stats['output_screenshots']}\n")
            f.write(f"  Replaced incomplete: {self.stats['replaced_incomplete']}\n")
            f.write(f"  Ignored noise:       {self.stats['ignored_noise']}\n")
            f.write(f"  Kept new info:       {self.stats['kept_new_info']}\n\n")
            
            f.write("CONFIGURATION:\n")
            for key, value in self.config.items():
                f.write(f"  {key}: {value}\n")
            f.write("\n")
            
            f.write("DECISION LOG:\n")
            f.write("-"*70 + "\n")
            for entry in self.decision_log:
                old_info = f"Frame {entry['old_frame']} ({entry['old_time']:.1f}s)" if entry['old_frame'] else "None"
                f.write(
                    f"[{entry['action']}] "
                    f"{old_info} -> "
                    f"Frame {entry['new_frame']} ({entry['new_time']:.1f}s) | "
                    f"{entry['reason']}\n"
                )
        
        print(f"Report saved: {report_path}")


# ---------------------- ENTRY POINT ----------------------
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        input_dir = sys.argv[1]
        taker = HumanScreenshotTaker()
        taker.process(input_dir)
    else:
        print("Usage: python human_screenshot_taker.py <path_to_screenshots_smart>")
        print("")
        print("Example:")
        print("  python human_screenshot_taker.py extracted_videos/VIDEO_ID/screenshots_smart")
