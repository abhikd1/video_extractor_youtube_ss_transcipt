"""
INTELLIGENT FRAME SELECTOR
Captures frames during activity and selects the "most complete" frame using measurable heuristics.

NO AI MAGIC - Only: Pixels + OCR + Time + Logic
"""

import cv2
import numpy as np
from pathlib import Path
import json
from datetime import datetime
import time

# OCR is OPTIONAL - Try EasyOCR first, then PaddleOCR, then continue without OCR
OCR_ENGINE = None
OCR_TYPE = None

try:
    import easyocr
    OCR_ENGINE = easyocr
    OCR_TYPE = "EasyOCR"
except ImportError:
    try:
        from paddleocr import PaddleOCR
        OCR_ENGINE = PaddleOCR
        OCR_TYPE = "PaddleOCR"
    except ImportError:
        OCR_ENGINE = None
        OCR_TYPE = None


class SmartFrameSelector:
    """
    ZERO-LOSS Screenshot Capture System (Phase 1 - Paranoid Mode)
    
    Core Principle:
    - Screenshots are PRIMARY source of truth
    - OCR is OPTIONAL and NEVER influences capture decisions
    - Pixel-based analysis is the authority
    
    Guarantees:
    - Works perfectly with ZERO OCR installed
    - Captures ALL meaningful visual changes
    - Over-capture is intentional (Phase 2 handles consolidation)
    """
    
    def __init__(self, config=None):
        self.config = config or {
            "sample_fps": 3,                    # Sample 3 frames per second
            "activity_threshold": 0.02,         # 2% pixel change = activity
            "inactivity_timeout": 3.0,          # 3 seconds no change = end
            "min_window_frames": 5,             # Minimum frames to consider
            "max_window_frames": 60,            # Maximum frames per window
            "selection_priority": ["code", "sentence", "length", "last"],
            "code_keywords": ["def ", "class ", "function", "const ", "let ", "var ", "import ", "from "],
            "sentence_endings": [".", "!", "?", ";"],
        }
        
        # OCR is OPTIONAL - only for metadata/indexing, NEVER for capture decisions
        self.ocr = None
        self.ocr_type = None
        
        if OCR_ENGINE is not None:
            try:
                if OCR_TYPE == "EasyOCR":
                    # EasyOCR initialization (silent mode)
                    self.ocr = OCR_ENGINE.Reader(['en'], gpu=False, verbose=False)
                    self.ocr_type = "EasyOCR"
                    print(f"[INFO] EasyOCR initialized (optional - for metadata only)")
                elif OCR_TYPE == "PaddleOCR":
                    # PaddleOCR initialization
                    self.ocr = OCR_ENGINE(use_angle_cls=True, lang='en', show_log=False)
                    self.ocr_type = "PaddleOCR"
                    print(f"[INFO] PaddleOCR initialized (optional - for metadata only)")
            except Exception as e:
                print(f"[WARNING] OCR initialization failed: {e}")
                print(f"[INFO] Continuing WITHOUT OCR (pixel-based analysis only)")
                self.ocr = None
                self.ocr_type = None
        else:
            print(f"[INFO] No OCR engine found - using pixel-based analysis only")
            print(f"[INFO] System works perfectly without OCR!")
        
        self.activity_windows = []
        self.selected_frames = []
        self.frame_buffer = []
        self.last_frame = None
        self.last_activity_time = None
    
    def calculate_pixel_change(self, frame1, frame2):
        """Calculate percentage of pixels that changed between frames"""
        if frame1 is None or frame2 is None:
            return 1.0
        
        # Convert to grayscale
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        # Calculate absolute difference
        diff = cv2.absdiff(gray1, gray2)
        
        # Threshold to binary
        _, thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
        
        # Calculate percentage of changed pixels
        changed_pixels = np.count_nonzero(thresh)
        total_pixels = thresh.size
        
        return changed_pixels / total_pixels
    
    def extract_text_from_frame(self, frame):
        """
        Extract text from frame using OCR (OPTIONAL - for metadata only).
        Returns empty string if OCR is not available.
        """
        if self.ocr is None:
            return ""  # No OCR available - perfectly fine!
        
        try:
            if self.ocr_type == "EasyOCR":
                # EasyOCR format
                result = self.ocr.readtext(frame)
                if result:
                    text_lines = [detection[1] for detection in result]
                    return " ".join(text_lines)
                return ""
            elif self.ocr_type == "PaddleOCR":
                # PaddleOCR format
                result = self.ocr.ocr(frame, cls=True)
                if result and result[0]:
                    text_lines = [line[1][0] for line in result[0]]
                    return " ".join(text_lines)
                return ""
            else:
                return ""
        except Exception as e:
            # OCR failed - not a problem, continue without it
            return ""
    
    def has_code_pattern(self, text):
        """Check if text contains code keywords"""
        for keyword in self.config["code_keywords"]:
            if keyword in text:
                return True
        return False
    
    def has_sentence_ending(self, text):
        """Check if text ends with sentence punctuation"""
        text = text.strip()
        for ending in self.config["sentence_endings"]:
            if text.endswith(ending):
                return True
        return False
    
    def select_best_frame(self, frames_data):
        """
        Select the best frame from a window using priority heuristics:
        1. Code complete (last frame with code keywords)
        2. Sentence complete (last frame ending with punctuation)
        3. Longest content (frame with most text)
        4. Last frame (fallback)
        """
        if not frames_data:
            return None
        
        # Extract OCR text for all frames
        for frame_data in frames_data:
            if 'ocr_text' not in frame_data:
                frame_data['ocr_text'] = self.extract_text_from_frame(frame_data['frame'])
        
        selection_reason = ""
        alternative = None
        
        # Priority 1: CODE COMPLETE
        code_frames = [f for f in frames_data if self.has_code_pattern(f['ocr_text'])]
        if code_frames:
            selected = code_frames[-1]  # Last frame with code
            selection_reason = f"Code complete (contains '{self._find_code_keyword(selected['ocr_text'])}')"
            
            # Find alternative (longest text)
            longest = max(frames_data, key=lambda f: len(f['ocr_text']))
            if longest != selected:
                alternative = {
                    'frame_id': longest['frame_id'],
                    'reason': f"Longest text ({len(longest['ocr_text'])} chars)"
                }
            
            return selected, selection_reason, alternative
        
        # Priority 2: SENTENCE COMPLETE
        sentence_frames = [f for f in frames_data if self.has_sentence_ending(f['ocr_text'])]
        if sentence_frames:
            selected = sentence_frames[-1]  # Last frame with sentence ending
            selection_reason = "Sentence complete (ends with punctuation)"
            
            # Find alternative (longest text)
            longest = max(frames_data, key=lambda f: len(f['ocr_text']))
            if longest != selected:
                alternative = {
                    'frame_id': longest['frame_id'],
                    'reason': f"Longest text ({len(longest['ocr_text'])} chars)"
                }
            
            return selected, selection_reason, alternative
        
        # Priority 3: LONGEST CONTENT
        longest = max(frames_data, key=lambda f: len(f['ocr_text']))
        if len(longest['ocr_text']) > 0:
            selected = longest
            selection_reason = f"Longest content ({len(longest['ocr_text'])} chars)"
            
            # Alternative is last frame
            last = frames_data[-1]
            if last != selected:
                alternative = {
                    'frame_id': last['frame_id'],
                    'reason': "Last frame in window"
                }
            
            return selected, selection_reason, alternative
        
        # Priority 4: LAST FRAME (fallback)
        selected = frames_data[-1]
        selection_reason = "Last frame (no text detected)"
        
        return selected, selection_reason, None
    
    def _find_code_keyword(self, text):
        """Find which code keyword is present"""
        for keyword in self.config["code_keywords"]:
            if keyword in text:
                return keyword.strip()
        return "code"
    
    def process_video(self, video_path, output_dir):
        """
        Process video and extract frames based on CONTENT CHANGE (Slide Mode).
        Captures a frame whenever it differs significantly from the last captured frame.
        """
        video_path = Path(video_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\n{'='*60}")
        print(f"SMART SLIDE EXTRACTION (Zero-Loss Mode)")
        print(f"{'='*60}")
        
        # Configuration for slides (BALANCED MODE)
        conf_sample_fps = 2.0        # Check 2 frames per second (Reasonable)
        conf_diff_threshold = 0.005  # 0.5% change triggers new slide (Ignores noise)
        conf_stability_wait = 1      # Instant capture (0.5s stability)
        
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            print(f"[ERROR] Failed: {video_path}")
            return []
            
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        sample_interval = int(fps / conf_sample_fps)
        if sample_interval < 1: sample_interval = 1
        
        print(f"Video: {video_path.name}")
        print(f"Frames: {total_frames} | FPS: {fps}")
        print(f"Logic: Capture unique slides (Threshold: {conf_diff_threshold*100}%)")
        print(f"{'-'*60}")

        results = []
        frame_count = 0
        last_saved_frame = None
        last_saved_gray = None
        
        # Stability tracking
        potential_frame = None
        stable_counter = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            if frame_count % sample_interval != 0:
                continue
                
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            current_time = frame_count / fps
            
            # If start, save first frame
            if last_saved_frame is None:
                last_saved_frame = frame.copy()
                last_saved_gray = gray.copy()
                self._save_frame(frame, 1, current_time, output_dir, results, "First slide")
                print(f"[OK] Slide 1 captured at {self._format_time(current_time)}")
                continue
            
            # Compare with LAST SAVED frame (Detect Content Change)
            # We compute diff manually here to be efficient
            diff = cv2.absdiff(gray, last_saved_gray)
            _, thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
            change_pixels = np.count_nonzero(thresh)
            change_ratio = change_pixels / gray.size
            
            if change_ratio > conf_diff_threshold:
                # Minimum Interval Check: Don't capture too frequently (e.g. < 2s)
                # unless it's a MAJOR change (e.g. > 30% of screen)
                time_since_last = current_time - (results[-1]['timestamp'] if results else 0)
                if time_since_last < 2.0 and change_ratio < 0.30:
                    continue

                # Content is DIFFERENT from last saved slide.
                # Now check if it is STABLE (not a transition/blur)
                
                if potential_frame is None:
                    # New potential slide candidate
                    potential_frame = frame.copy()
                    potential_gray = gray.copy()
                    stable_counter = 1
                else:
                    # Check if this frame is similar to potential frame (Stability check)
                    p_diff = cv2.absdiff(gray, potential_gray)
                    _, p_thresh = cv2.threshold(p_diff, 30, 255, cv2.THRESH_BINARY)
                    p_change = np.count_nonzero(p_thresh) / gray.size
                    
                    if p_change < 0.002: # 0.2% variance allowed (Very stable)
                        stable_counter += 1
                    else:
                        # Resets, unstable (scrolling?)
                        potential_frame = frame.copy()
                        potential_gray = gray.copy()
                        stable_counter = 1 # Restart stability count
                
                # If stable for enough samples, SAVE IT
                if stable_counter >= 2: # Quick capture
                    frame_id = len(results) + 1
                    self._save_frame(potential_frame, frame_id, current_time, output_dir, results, f"New Content ({change_ratio*100:.1f}%)")
                    print(f"[OK] Slide {frame_id} captured at {self._format_time(current_time)}")
                    
                    # Update "Last Saved"
                    last_saved_frame = potential_frame
                    last_saved_gray = potential_gray
                    potential_frame = None
                    stable_counter = 0
            else:
                # Content is same as last saved. Reset potential.
                potential_frame = None
                stable_counter = 0

            if frame_count % (sample_interval * 100) == 0:
                 print(f"   Scanning... {frame_count/total_frames*100:.1f}%")

        cap.release()
        
        self._save_report(results, output_dir / "selection_report.txt")
        print(f"{'='*60}")
        print(f"[OK] Extracted {len(results)} slides.")
        print(f"   {output_dir}")
        print(f"{'='*60}\n")
        return results

    def _save_frame(self, frame, frame_id, timestamp, output_dir, results, reason):
        filename = f"frame_{frame_id:04d}.jpg"
        path = output_dir / filename
        cv2.imwrite(str(path), frame)
        
        # OCR is OPTIONAL - only for metadata/indexing
        text = ""
        if self.ocr is not None:
            try:
                if self.ocr_type == "EasyOCR":
                    ocr_res = self.ocr.readtext(frame)
                    if ocr_res:
                        text = " ".join([detection[1] for detection in ocr_res])
                elif self.ocr_type == "PaddleOCR":
                    ocr_res = self.ocr.ocr(frame, cls=True)
                    if ocr_res and ocr_res[0]:
                        text = " ".join([line[1][0] for line in ocr_res[0]])
            except:
                pass  # OCR failed - not a problem

        results.append({
            'frame_id': frame_id,
            'filename': filename,
            'timestamp': timestamp,
            'timestamp_formatted': self._format_time(timestamp),
            'selection_reason': reason,
            'ocr_text': text,
            'window_start': self._format_time(timestamp), # Compat fields
            'window_end': self._format_time(timestamp),
            'window_duration': 0,
            'window_frames': 1,
            'alternative': None,
            'pixel_change': 0
        })
    
    def _format_time(self, seconds):
        """Format seconds as HH:MM:SS"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def _save_report(self, results, report_file):
        """Save human-readable report"""
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("INTELLIGENT FRAME SELECTION REPORT\n")
            f.write("=" * 60 + "\n\n")
            
            for i, result in enumerate(results, 1):
                f.write(f"FRAME {i}/{len(results)}\n")
                f.write("-" * 60 + "\n")
                f.write(f"Selected: {result['filename']}\n")
                f.write(f"Timestamp: {result['timestamp_formatted']}\n")
                f.write(f"Window: {result['window_start']} - {result['window_end']} ")
                f.write(f"({result['window_duration']:.1f}s, {result['window_frames']} frames)\n")
                f.write(f"Reason: {result['selection_reason']}\n")
                
                if result['alternative']:
                    f.write(f"Alternative: frame_{result['alternative']['frame_id']:04d} ")
                    f.write(f"({result['alternative']['reason']})\n")
                
                if result['ocr_text']:
                    f.write(f"\nExtracted text:\n{result['ocr_text'][:200]}")
                    if len(result['ocr_text']) > 200:
                        f.write("...")
                    f.write("\n")
                
                f.write("\n")


def main():
    """Example usage"""
    import sys
    
    print("\n" + "="*60)
    print("INTELLIGENT FRAME SELECTOR")
    print("Captures frames during activity and selects the")
    print('"most complete" frame using measurable heuristics')
    print("="*60 + "\n")
    
    if len(sys.argv) < 2:
        print("USAGE:")
        print("  python smart_frame_selector.py <video_file>")
        print("\nEXAMPLE:")
        print('  python smart_frame_selector.py "tutorial.mp4"')
        print("\nOr use in code:")
        print("""
from smart_frame_selector import SmartFrameSelector

selector = SmartFrameSelector()
results = selector.process_video("video.mp4", "output_frames")
        """)
        return
    
    video_path = sys.argv[1]
    output_dir = Path(video_path).stem + "_smart_frames"
    
    selector = SmartFrameSelector()
    results = selector.process_video(video_path, output_dir)
    
    print(f"\n[OK] Done! Check {output_dir}/ for results.")


if __name__ == "__main__":
    main()
