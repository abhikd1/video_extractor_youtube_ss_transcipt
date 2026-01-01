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

try:
    from paddleocr import PaddleOCR
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    print("⚠️  PaddleOCR not installed. Install with: pip install paddleocr")


class SmartFrameSelector:
    """
    Intelligent frame selection based on measurable heuristics:
    1. Activity detection (pixel changes)
    2. Frame selection (code/sentence/length/last)
    3. Explainable decisions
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
        
        if OCR_AVAILABLE:
            self.ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
        else:
            self.ocr = None
        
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
        """Extract text from frame using OCR"""
        if not OCR_AVAILABLE or self.ocr is None:
            return ""
        
        try:
            result = self.ocr.ocr(frame, cls=True)
            if result and result[0]:
                text_lines = [line[1][0] for line in result[0]]
                return " ".join(text_lines)
            return ""
        except Exception as e:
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
        Process video and extract intelligent frames
        
        Returns:
            List of selected frames with explanations
        """
        video_path = Path(video_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\n{'='*60}")
        print(f"🎬 INTELLIGENT FRAME SELECTION")
        print(f"{'='*60}")
        print(f"Video: {video_path.name}")
        print(f"Output: {output_dir}")
        print(f"\nConfiguration:")
        print(f"  Sample FPS: {self.config['sample_fps']}")
        print(f"  Activity threshold: {self.config['activity_threshold']*100}%")
        print(f"  Inactivity timeout: {self.config['inactivity_timeout']}s")
        print(f"{'='*60}\n")
        
        # Open video
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            print(f"❌ Failed to open video: {video_path}")
            return []
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps
        
        print(f"📊 Video info:")
        print(f"   FPS: {fps:.2f}")
        print(f"   Total frames: {total_frames}")
        print(f"   Duration: {duration:.2f}s")
        print(f"   Sample interval: {int(fps / self.config['sample_fps'])} frames\n")
        
        # Processing variables
        frame_interval = int(fps / self.config['sample_fps'])
        frame_count = 0
        sampled_count = 0
        current_window = []
        window_start_time = None
        
        results = []
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            
            # Sample frames at configured FPS
            if frame_count % frame_interval != 0:
                continue
            
            sampled_count += 1
            current_time = frame_count / fps
            
            # Calculate pixel change
            pixel_change = self.calculate_pixel_change(self.last_frame, frame)
            
            # Detect activity
            is_active = pixel_change > self.config['activity_threshold']
            
            if is_active:
                # Activity detected
                if not current_window:
                    # Start new window
                    window_start_time = current_time
                    print(f"🟢 Activity started at {self._format_time(current_time)}")
                
                # Add frame to window
                current_window.append({
                    'frame': frame.copy(),
                    'frame_id': sampled_count,
                    'timestamp': current_time,
                    'pixel_change': pixel_change
                })
                
                self.last_activity_time = current_time
            
            else:
                # No activity
                if current_window:
                    # Check if window should end
                    time_since_activity = current_time - self.last_activity_time
                    
                    if time_since_activity >= self.config['inactivity_timeout']:
                        # End window and select best frame
                        window_end_time = current_time
                        window_duration = window_end_time - window_start_time
                        
                        print(f"🔴 Activity ended at {self._format_time(window_end_time)}")
                        print(f"   Window: {window_duration:.1f}s, {len(current_window)} frames")
                        
                        # Select best frame
                        selected, reason, alternative = self.select_best_frame(current_window)
                        
                        if selected:
                            # Save selected frame
                            frame_filename = f"frame_{selected['frame_id']:04d}.jpg"
                            frame_path = output_dir / frame_filename
                            cv2.imwrite(str(frame_path), selected['frame'])
                            
                            result = {
                                'frame_id': selected['frame_id'],
                                'filename': frame_filename,
                                'timestamp': selected['timestamp'],
                                'timestamp_formatted': self._format_time(selected['timestamp']),
                                'window_start': self._format_time(window_start_time),
                                'window_end': self._format_time(window_end_time),
                                'window_duration': window_duration,
                                'window_frames': len(current_window),
                                'selection_reason': reason,
                                'alternative': alternative,
                                'ocr_text': selected.get('ocr_text', ''),
                                'pixel_change': selected['pixel_change']
                            }
                            
                            results.append(result)
                            
                            print(f"   ✅ Selected: {frame_filename}")
                            print(f"   Reason: {reason}")
                            if alternative:
                                print(f"   Alternative: frame_{alternative['frame_id']:04d} ({alternative['reason']})")
                            print()
                        
                        # Reset window
                        current_window = []
                        window_start_time = None
            
            self.last_frame = frame.copy()
            
            # Progress indicator
            if sampled_count % 100 == 0:
                progress = (frame_count / total_frames) * 100
                print(f"   Processing... {progress:.1f}% ({sampled_count} frames sampled)")
        
        cap.release()
        
        # Handle any remaining window
        if current_window:
            print(f"🔴 Processing final window...")
            selected, reason, alternative = self.select_best_frame(current_window)
            
            if selected:
                frame_filename = f"frame_{selected['frame_id']:04d}.jpg"
                frame_path = output_dir / frame_filename
                cv2.imwrite(str(frame_path), selected['frame'])
                
                result = {
                    'frame_id': selected['frame_id'],
                    'filename': frame_filename,
                    'timestamp': selected['timestamp'],
                    'timestamp_formatted': self._format_time(selected['timestamp']),
                    'window_start': self._format_time(window_start_time),
                    'window_end': self._format_time(duration),
                    'window_duration': duration - window_start_time,
                    'window_frames': len(current_window),
                    'selection_reason': reason,
                    'alternative': alternative,
                    'ocr_text': selected.get('ocr_text', ''),
                    'pixel_change': selected['pixel_change']
                }
                
                results.append(result)
                print(f"   ✅ Selected: {frame_filename} ({reason})")
        
        # Save results
        results_file = output_dir / "selection_report.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        # Save human-readable report
        report_file = output_dir / "selection_report.txt"
        self._save_report(results, report_file)
        
        print(f"\n{'='*60}")
        print(f"✅ PROCESSING COMPLETE")
        print(f"{'='*60}")
        print(f"Total frames sampled: {sampled_count}")
        print(f"Activity windows detected: {len(results)}")
        print(f"Frames selected: {len(results)}")
        print(f"Compression ratio: {sampled_count}/{len(results)} = {sampled_count/max(len(results),1):.1f}x")
        print(f"\nOutput:")
        print(f"  📁 Frames: {output_dir}")
        print(f"  📊 Report: {results_file}")
        print(f"  📄 Summary: {report_file}")
        print(f"{'='*60}\n")
        
        return results
    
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
    
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║         INTELLIGENT FRAME SELECTOR                        ║
    ║                                                           ║
    ║  Captures frames during activity and selects the          ║
    ║  "most complete" frame using measurable heuristics        ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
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
    
    print(f"\n✅ Done! Check {output_dir}/ for results.")


if __name__ == "__main__":
    main()
