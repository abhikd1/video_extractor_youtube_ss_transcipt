"""
COMPLETE ZERO-LOSS SYSTEM WITH INTELLIGENT FRAME SELECTION
Combines YouTube extraction with smart frame selection
"""

from extract_all import VideoExtractor
from smart_frame_selector import SmartFrameSelector
from screenshot_consolidator import ScreenshotConsolidator
from pathlib import Path
import json


class CompleteVideoProcessor:
    """
    Complete video processing pipeline:
    1. Extract YouTube video (transcript + metadata)
    2. Download video
    3. Intelligently select frames (activity-based)
    4. Run OCR on selected frames
    5. Generate complete report
    """
    
    def __init__(self):
        self.extractor = None
        self.selector = SmartFrameSelector()
        self.consolidator = ScreenshotConsolidator()
    
    def process_youtube_video(self, url, use_smart_selection=True):
        """
        Process YouTube video with intelligent frame selection
        
        Args:
            url: YouTube video URL
            use_smart_selection: If True, uses intelligent frame selection
                                If False, uses simple interval-based extraction
        
        Returns:
            Complete processing results
        """
        print(f"\n{'='*70}")
        print(f"COMPLETE ZERO-LOSS VIDEO PROCESSING")
        print(f"{'='*70}\n")
        
        # Step 1: Extract transcript and metadata
        print("STEP 1: Extracting transcript and metadata...")
        self.extractor = VideoExtractor(url)
        self.extractor.extract_transcript()
        self.extractor.extract_metadata()
        
        video_title = self.extractor.data['metadata']['title'] if self.extractor.data['metadata'] else "Unknown"
        
        # Sanitize for printing
        import sys
        if isinstance(video_title, str):
            safe_title = video_title.encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding)
        else:
            safe_title = str(video_title)
            
        print(f"[OK] Video: {safe_title}\n")
        
        # Step 2: Download video
        print("STEP 2: Downloading video...")
        if not self.extractor.download_video():
            print("[ERROR] Failed to download video")
            return None
        print("[OK] Video downloaded\n")
        
        # Step 3: Frame selection
        if use_smart_selection:
            print("STEP 3: Intelligent frame selection (PHASE 1 - Paranoid Capture)...")
            print("   (Activity detection + capturing ALL intermediate states)\n")
            
            # Get video file path from extractor data or fallback
            if self.extractor.data.get('video_file'):
                video_file = Path(self.extractor.data['video_file'])
            else:
                # Try finding any mp4 in the directory
                mp4s = list(self.extractor.output_dir.glob("*.mp4"))
                if mp4s:
                    video_file = mp4s[0]
                else:
                    video_file = self.extractor.output_dir / "video.mp4"
            
            print(f"[INFO] Processing video file: {video_file.name}")
            screenshots_dir = self.extractor.output_dir / "screenshots_smart"
            
            results = self.selector.process_video(video_file, screenshots_dir)
            
            print(f"[OK] Phase 1 complete: Captured {len(results)} frames (including intermediates)\n")
            
            # PHASE 2: POST-CAPTURE CONSOLIDATION
            print("STEP 3.5: Post-capture consolidation (PHASE 2 - Zero-Loss Filtering)...")
            print("   (Removing redundant 33%, 66% intermediate states)\n")
            
            consolidation_result = self.consolidator.consolidate(screenshots_dir)
            
            if consolidation_result:
                print(f"[OK] Phase 2 complete: Reduced to {consolidation_result['stats']['final_count']} unique screenshots\n")
                print(f"   Removed {consolidation_result['stats']['redundant_removed']} redundant intermediates")
                print(f"   Consolidated: {consolidation_result['output_dir']}\n")
            
        
        else:
            print("STEP 3: Simple interval-based frame extraction...")
            self.extractor.extract_frames(interval_seconds=10)
            print("[OK] Frames extracted\n")
        
        # Step 4: OCR on selected frames
        print("STEP 4: Running OCR on selected frames...")
        
        if use_smart_selection:
            from ocr_processor import OCRProcessor
            processor = OCRProcessor()
            ocr_results = processor.process_directory(screenshots_dir)
            print("[OK] OCR complete\n")
        
        # Step 5: Generate complete report
        print("STEP 5: Generating complete report...")
        self._generate_complete_report(use_smart_selection)
        print("[OK] Report generated\n")
        
        print(f"{'='*70}")
        print(f"PROCESSING COMPLETE")
        print(f"{'='*70}")
        print(f"Output directory: {self.extractor.output_dir}")
        print(f"\nFiles created:")
        print(f"  transcript.txt - Full transcript")
        print(f"  metadata.json - Video details")
        
        if use_smart_selection:
            print(f"\n  TWO-PHASE SCREENSHOT SYSTEM:")
            print(f"     Phase 1 (Paranoid Capture):")
            print(f"       screenshots_smart/ - All captured frames (including intermediates)")
            print(f"       selection_report.txt - Capture log")
            print(f"     Phase 2 (Zero-Loss Consolidation):")
            print(f"       screenshots_smart_consolidated/ - Final unique screenshots")
            print(f"       consolidation_report.json - Redundancy analysis")
            print(f"       consolidation_report.txt - Human-readable report")
        else:
            print(f"  screenshots/ - All frames (interval-based)")
        
        print(f"  ocr_text.txt - Extracted text from frames")
        print(f"  complete_report.md - Full analysis")
        print(f"{'='*70}\n")
        
        return {
            'video_id': self.extractor.video_id,
            'output_dir': str(self.extractor.output_dir),
            'transcript_segments': len(self.extractor.data.get('transcript', [])),
            'frames_selected': len(results) if use_smart_selection else 'N/A',
            'smart_selection': use_smart_selection
        }
    
    def _generate_complete_report(self, smart_selection):
        """Generate a complete markdown report"""
        report_file = self.extractor.output_dir / "complete_report.md"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# Complete Video Analysis Report\n\n")
            
            # Video info
            if self.extractor.data['metadata']:
                meta = self.extractor.data['metadata']
                f.write("## Video Information\n\n")
                f.write(f"**Title:** {meta.get('title', 'N/A')}\n\n")
                f.write(f"**Channel:** {meta.get('channel', 'N/A')}\n\n")
                f.write(f"**Duration:** {meta.get('duration_formatted', 'N/A')}\n\n")
                f.write(f"**Upload Date:** {meta.get('upload_date', 'N/A')}\n\n")
                f.write(f"**Views:** {meta.get('view_count', 'N/A'):,}\n\n")
                f.write(f"**URL:** {self.extractor.url}\n\n")
            
            # Transcript summary
            if self.extractor.data['transcript']:
                f.write("## Transcript Summary\n\n")
                f.write(f"**Total segments:** {len(self.extractor.data['transcript'])}\n\n")
                f.write(f"**First 500 characters:**\n\n")
                
                transcript_file = self.extractor.output_dir / "transcript.txt"
                if transcript_file.exists():
                    with open(transcript_file, 'r', encoding='utf-8') as tf:
                        preview = tf.read(500)
                        f.write(f"```\n{preview}...\n```\n\n")
            
            # Frame selection summary
            if smart_selection:
                f.write("## Intelligent Frame Selection\n\n")
                f.write("Frames were selected using activity detection and measurable heuristics:\n\n")
                f.write("1. **Activity Detection:** Pixel change > 2%\n")
                f.write("2. **Selection Priority:**\n")
                f.write("   - Code complete (last frame with code keywords)\n")
                f.write("   - Sentence complete (last frame ending with punctuation)\n")
                f.write("   - Longest content (frame with most text)\n")
                f.write("   - Last frame (fallback)\n\n")
                
                selection_report = self.extractor.output_dir / "screenshots_smart" / "selection_report.json"
                if selection_report.exists():
                    with open(selection_report, 'r') as sr:
                        results = json.load(sr)
                        f.write(f"**Windows detected:** {len(results)}\n\n")
                        f.write(f"**Frames selected:** {len(results)}\n\n")
                        
                        # Show first few selections
                        f.write("### Sample Selections\n\n")
                        for i, result in enumerate(results[:5], 1):
                            f.write(f"**Frame {i}:** {result['filename']}\n")
                            f.write(f"- Timestamp: {result['timestamp_formatted']}\n")
                            f.write(f"- Reason: {result['selection_reason']}\n")
                            if result.get('alternative'):
                                f.write(f"- Alternative: frame_{result['alternative']['frame_id']:04d} ({result['alternative']['reason']})\n")
                            f.write("\n")
            
            # OCR summary
            ocr_file = self.extractor.output_dir / "ocr_text.txt"
            if ocr_file.exists():
                f.write("## Extracted Text (OCR)\n\n")
                with open(ocr_file, 'r', encoding='utf-8') as of:
                    ocr_preview = of.read(500)
                    f.write(f"**First 500 characters:**\n\n")
                    f.write(f"```\n{ocr_preview}...\n```\n\n")
            
            f.write("## Files Generated\n\n")
            f.write("- `transcript.txt` - Full timestamped transcript\n")
            f.write("- `metadata.json` - Complete video metadata\n")
            
            if smart_selection:
                f.write("- `screenshots_smart/` - Intelligently selected frames\n")
                f.write("- `screenshots_smart/selection_report.txt` - Selection explanations\n")
            else:
                f.write("- `screenshots/` - All frames (interval-based)\n")
            
            f.write("- `ocr_text.txt` - Text extracted from frames\n")
            f.write("- `complete_report.md` - This report\n\n")
            
            f.write("---\n\n")
            f.write("*Generated by Complete Zero-Loss Video Processing System*\n")


def main():
    """Interactive CLI"""
    import sys
    
    print("\n" + "="*70)
    print("COMPLETE ZERO-LOSS VIDEO PROCESSOR")
    print("YouTube Extraction + Intelligent Frame Selection")
    print("="*70 + "\n")
    
    if len(sys.argv) < 2:
        print("\nUSAGE:")
        print("  python complete_processor.py <youtube_url> [--simple]")
        print("\nEXAMPLES:")
        print('  python complete_processor.py "https://youtube.com/watch?v=abc123"')
        print('  python complete_processor.py "https://youtube.com/watch?v=abc123" --simple')
        print("\nMODES:")
        print("  Default: Intelligent frame selection (activity-based)")
        print("  --simple: Simple interval-based extraction")
        return
    
    url = sys.argv[1]
    use_smart = "--simple" not in sys.argv
    
    processor = CompleteVideoProcessor()
    result = processor.process_youtube_video(url, use_smart_selection=use_smart)
    
    if result:
        print(f"\n[OK] Processing complete!")
        print(f"   Output: {result['output_dir']}")


if __name__ == "__main__":
    main()
