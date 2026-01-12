import os
import sys
import subprocess
from pathlib import Path
from extract_all import VideoExtractor
from smart_frame_selector import SmartFrameSelector
from screenshot_consolidator import ScreenshotConsolidator

def run_adaptive_pipeline(url):
    print("\n" + "="*70)
    print("KNOWLEDGE MACHINE - ADAPTIVE RESEARCH LOGIC")
    print("="*70 + "\n")

    # Step 1: Extraction (Metadata + Chapters)
    print("[STEP 1] Extracting Video Data...")
    extractor = VideoExtractor(url)
    extractor.extract_metadata() 
    # extractor.extract_transcript() # Skipping due to known bug in old version
    
    # Step 2: Download
    print("\n[STEP 2] Downloading Video...")
    extractor.download_video(quality='480p')
    video_path = extractor.output_dir / f"{extractor.video_id}.mp4"
    
    # Step 3: Smart Selection (Paranoid Mode)
    print("\n[STEP 3] Smart Frame Selection (Activity Detection)...")
    smart_dir = extractor.output_dir / "screenshots_smart"
    
    # Adaptive Sampling: 5 FPS (Extreme Precision for Code)
    # The new 'Auto-Switch' logic in Phase 1 now handles the load efficiently.
    import smart_frame_selector
    smart_frame_selector.OCR_ENGINE = None 
    
    # We must provide a FULL config or the class will lose its activity detection rules
    custom_config = {
        "sample_fps": 5.0,
        "activity_threshold": 0.02, # This triggers the 'Slide' logic, while code uses 0.002 automatically
        "inactivity_timeout": 3.0,
        "min_window_frames": 2,
        "max_window_frames": 60,
        "selection_priority": ["last"]
    }
    selector = SmartFrameSelector(config=custom_config)
    selector.process_video(str(video_path), str(smart_dir))
    
    # Step 4: Adaptive Consolidation (Adaptive SSIM)
    print("\n[STEP 4] Adaptive Consolidation (Research Thresholds)...")
    consolidator = ScreenshotConsolidator()
    final_path = consolidator.consolidate(str(smart_dir))
    
    print("\n" + "="*70)
    print("SUCCESS: ADAPTIVE KNOWLEDGE EXTRACTION COMPLETE")
    print(f"Final Study Slides: {final_path}")
    print("="*70 + "\n")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_adaptive_pipeline(sys.argv[1])
    else:
        print("Usage: python adaptive_pipeline.py <YOUTUBE_URL>")
