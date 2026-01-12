"""
ZERO-MISS HUMAN SCREENSHOT SYSTEM
==================================

CORE PHILOSOPHY:
"Screenshots are MEMORY, not STORAGE."
Memory must be REDUNDANT to be reliable.
Compression comes AFTER memory, never before.

GOLDEN RULE:
PHASE 1 PRIORITY: NEVER MISS
PHASE 2 PRIORITY: NEVER DELETE WRONG

PRIMARY OBJECTIVE:
100% INFORMATION CAPTURE — EVEN AT THE COST OF REDUNDANCY

If there is a trade-off:
❌ Fewer screenshots
✅ More screenshots but complete information
→ ALWAYS choose MORE screenshots

ACCEPTABLE OUTCOMES:
✅ 150 screenshots → OK
✅ 200 screenshots → OK  
✅ 300 screenshots → OK
❌ Missing even ONE concept → NOT OK
"""

import cv2
import numpy as np
from pathlib import Path
import json
import re
from datetime import timedelta

# OCR Engine (optional for Phase 1, but useful for metadata)
try:
    import easyocr
    OCR_READER = easyocr.Reader(['en'], gpu=False)
    OCR_ENGINE = "easyocr"
except ImportError:
    try:
        from paddleocr import PaddleOCR
        OCR_READER = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
        OCR_ENGINE = "paddleocr"
    except ImportError:
        OCR_ENGINE = None


class ZeroMissCapture:
    """
    PHASE 1: PARANOID HUMAN CAPTURE (ZERO MISS)
    
    Rules:
    - Capture aggressively
    - Capture partial states
    - Capture intermediate writing
    - Capture evolving slides
    - NO deduplication
    - NO intelligence
    - NO "wait for completion"
    
    Goal: "If a human blinked, they would still not miss information."
    
    Expected output: 100-250 screenshots for 15-20 min video
    This is CORRECT, not a problem.
    """
    
    def __init__(self, config=None):
        self.config = config or {
            # PARANOID SETTINGS (designed to NEVER miss)
            "sample_fps": 5.0,              # Check 5 frames per second
            "change_threshold": 0.0003,     # 0.03% change = capture (VERY sensitive)
            "min_stable_frames": 1,         # Capture after just 1 frame (no waiting)
            "visual_state_duration_ms": 300, # If visible for 300ms, capture it
            
            # NOISE FILTERS (ONLY these are ignored)
            "ignore_cursor_only": True,
            "ignore_ticker_only": True,
            "cursor_region_size": 50,       # Pixels to ignore around cursor
            
            # METADATA (optional, for Phase 2)
            "enable_ocr": False,            # OCR slows down Phase 1, do in Phase 2
        }
        
        self.stats = {
            "total_frames": 0,
            "frames_checked": 0,
            "screenshots_taken": 0,
            "changes_detected": 0,
            "noise_ignored": 0,
        }
        
        self.capture_log = []
    
    def process_video(self, video_path, output_dir):
        """
        Process video with ZERO-MISS capture strategy.
        
        This behaves like a human finger on the screenshot button.
        """
        video_path = Path(video_path)
        output_path = Path(output_dir)
        
        if not video_path.exists():
            print(f"[ERROR] Video not found: {video_path}")
            return None
        
        # Create output directory
        output_path.mkdir(parents=True, exist_ok=True)
        
        print(f"\n{'='*70}")
        print(f"PHASE 1: ZERO-MISS PARANOID CAPTURE")
        print(f"{'='*70}")
        print(f"Video: {video_path.name}")
        print(f"Output: {output_path}")
        print(f"")
        print(f"Strategy: CAPTURE EVERYTHING (cleanup in Phase 2)")
        print(f"Expected: 100-250 screenshots for 15-20 min video")
        print(f"")
        
        # Open video
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            print(f"[ERROR] Could not open video")
            return None
        
        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration_sec = total_frames / fps if fps > 0 else 0
        
        self.stats["total_frames"] = total_frames
        
        print(f"Video info:")
        print(f"  FPS: {fps:.2f}")
        print(f"  Total frames: {total_frames}")
        print(f"  Duration: {duration_sec/60:.1f} minutes")
        print(f"  Sampling: Every {1/self.config['sample_fps']:.2f} seconds")
        print(f"")
        
        # Calculate frame skip
        frame_skip = max(1, int(fps / self.config["sample_fps"]))
        
        # State tracking
        last_captured_frame = None
        last_captured_time = -999
        screenshot_count = 0
        
        frame_idx = 0
        progress_interval = max(1, total_frames // 20)  # 20 progress updates
        
        print(f"Processing...")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Progress
            if frame_idx % progress_interval == 0:
                progress = (frame_idx / total_frames) * 100
                print(f"  {progress:.1f}% - {screenshot_count} screenshots captured")
            
            # Sample frames
            if frame_idx % frame_skip == 0:
                self.stats["frames_checked"] += 1
                timestamp_sec = frame_idx / fps
                
                # DECISION: Should we capture this frame?
                should_capture, reason = self._should_capture(
                    frame, 
                    last_captured_frame,
                    timestamp_sec,
                    last_captured_time
                )
                
                if should_capture:
                    # CAPTURE!
                    screenshot_count += 1
                    screenshot_name = f"frame_{screenshot_count:04d}.jpg"
                    screenshot_path = output_path / screenshot_name
                    
                    cv2.imwrite(str(screenshot_path), frame)
                    
                    # Log
                    self._log_capture(screenshot_count, timestamp_sec, reason)
                    
                    # Update state
                    last_captured_frame = frame.copy()
                    last_captured_time = timestamp_sec
                    self.stats["screenshots_taken"] += 1
            
            frame_idx += 1
        
        cap.release()
        
        print(f"")
        print(f"{'='*70}")
        print(f"PHASE 1 COMPLETE")
        print(f"{'='*70}")
        print(f"Screenshots captured: {self.stats['screenshots_taken']}")
        print(f"Frames checked: {self.stats['frames_checked']}")
        print(f"Changes detected: {self.stats['changes_detected']}")
        print(f"Noise ignored: {self.stats['noise_ignored']}")
        print(f"")
        
        # Save report
        self._save_report(output_path)
        
        return {
            "stats": self.stats,
            "output_dir": str(output_path)
        }
    
    def _should_capture(self, current_frame, last_frame, current_time, last_time):
        """
        CORE DECISION LOGIC: Should we capture this frame?
        
        Rules (in order):
        1. First frame? → YES
        2. ANY visual change > threshold? → YES
        3. Only cursor/ticker changed? → NO
        4. Uncertain? → YES (err on safety)
        
        Returns:
            (should_capture, reason)
        """
        # Rule 1: First frame
        if last_frame is None:
            return True, "First frame"
        
        # Rule 2: Calculate visual change
        change_ratio = self._calculate_change(current_frame, last_frame)
        
        if change_ratio > self.config["change_threshold"]:
            self.stats["changes_detected"] += 1
            
            # Check if it's just noise (cursor/ticker)
            if self._is_noise_only(current_frame, last_frame, change_ratio):
                self.stats["noise_ignored"] += 1
                return False, "Noise only (cursor/ticker)"
            
            # Real change detected
            return True, f"Visual change: {change_ratio*100:.3f}%"
        
        # Rule 3: No significant change
        return False, "No change"
    
    def _calculate_change(self, frame1, frame2):
        """
        Calculate percentage of pixels that changed.
        
        This is VERY sensitive by design.
        """
        # Convert to grayscale
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        # Absolute difference
        diff = cv2.absdiff(gray1, gray2)
        
        # Threshold (anything > 10 intensity = changed)
        _, thresh = cv2.threshold(diff, 10, 255, cv2.THRESH_BINARY)
        
        # Calculate ratio
        changed_pixels = np.count_nonzero(thresh)
        total_pixels = thresh.size
        
        return changed_pixels / total_pixels
    
    def _is_noise_only(self, frame1, frame2, change_ratio):
        """
        Check if the change is ONLY noise (cursor, ticker, etc.).
        
        This is conservative - we only filter OBVIOUS noise.
        """
        # If change is very small, might be noise
        if change_ratio < 0.001:  # Less than 0.1%
            # Check if change is localized (cursor-like)
            gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
            diff = cv2.absdiff(gray1, gray2)
            
            # Find changed regions
            _, thresh = cv2.threshold(diff, 10, 255, cv2.THRESH_BINARY)
            
            # If change is in small region (cursor-sized), it's noise
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if len(contours) > 0:
                max_area = max(cv2.contourArea(c) for c in contours)
                total_area = thresh.size
                
                if max_area / total_area < 0.001:  # Less than 0.1% of screen
                    return True  # Likely cursor
        
        return False  # Not noise, real change
    
    def _log_capture(self, screenshot_num, timestamp_sec, reason):
        """Log capture decision."""
        self.capture_log.append({
            "screenshot": screenshot_num,
            "timestamp": timestamp_sec,
            "time_formatted": str(timedelta(seconds=int(timestamp_sec))),
            "reason": reason
        })
    
    def _save_report(self, output_path):
        """Save capture report."""
        report_path = output_path / "capture_report.txt"
        
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("="*70 + "\n")
            f.write("PHASE 1: ZERO-MISS PARANOID CAPTURE REPORT\n")
            f.write("="*70 + "\n\n")
            
            f.write("STATISTICS:\n")
            f.write(f"  Total frames in video: {self.stats['total_frames']}\n")
            f.write(f"  Frames checked: {self.stats['frames_checked']}\n")
            f.write(f"  Screenshots captured: {self.stats['screenshots_taken']}\n")
            f.write(f"  Changes detected: {self.stats['changes_detected']}\n")
            f.write(f"  Noise ignored: {self.stats['noise_ignored']}\n\n")
            
            f.write("CONFIGURATION:\n")
            for key, value in self.config.items():
                f.write(f"  {key}: {value}\n")
            f.write("\n")
            
            f.write("CAPTURE LOG:\n")
            f.write("-"*70 + "\n")
            for entry in self.capture_log:
                f.write(
                    f"Screenshot {entry['screenshot']:04d} | "
                    f"{entry['time_formatted']} | "
                    f"{entry['reason']}\n"
                )
        
        print(f"Report saved: {report_path}")


# ---------------------- ENTRY POINT ----------------------
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python zero_miss_capture.py <video_path> <output_dir>")
        print("")
        print("Example:")
        print("  python zero_miss_capture.py video.mp4 screenshots_paranoid")
        sys.exit(1)
    
    video_path = sys.argv[1]
    output_dir = sys.argv[2]
    
    capturer = ZeroMissCapture()
    result = capturer.process_video(video_path, output_dir)
    
    if result:
        print(f"\n[SUCCESS] Captured {result['stats']['screenshots_taken']} screenshots")
        print(f"Output: {result['output_dir']}")
    else:
        print(f"\n[ERROR] Capture failed")
        sys.exit(1)
