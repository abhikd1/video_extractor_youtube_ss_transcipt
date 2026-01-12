"""
COMPLETE PROCESSOR (MASTER PIPELINE)
=====================================
Orchestrates the "Zero Miss" video extraction pipeline.

1. DOWNLOAD: yt-dlp
2. PHASE 1: Paranoid Capture (smart_frame_selector.py)
   - Captures EVERYTHING (3 FPS).
3. PHASE 2: Safe Cleanup (screenshot_consolidator.py)
   - Intelligently merges redundant frames.
4. REPORT: Generates final summary.
"""

import sys
import os
import shutil
from pathlib import Path
import subprocess
import time
import re
from smart_frame_selector import SmartFrameSelector
from screenshot_consolidator import ScreenshotConsolidator

def run_pipeline(url_or_path):
    # 1. SETUP
    print(f"\n{'='*70}")
    print(f"ZERO-MISS VIDEO EXTRACTION PIPELINE")
    print(f"{'='*70}")
    
    # Download or finding file
    video_path = _get_video(url_or_path)
    if not video_path: return
    
    # Robustly get Video ID (sanitized)
    video_id = video_path.stem
    # If the stem still contains junk like ?si=, clean it
    video_id = re.split(r'[?#&]', video_id)[0]
    
    base_dir = Path("extracted_videos") / video_id
    base_dir.mkdir(parents=True, exist_ok=True)
    
    # 2. PHASE 1: PARANOID CAPTURE
    # ----------------------------------------------------------------
    phase1_output = base_dir / "screenshots_paranoid"
    
    print(f"\n[PIPELINE] STEP 1: PARANOID CAPTURE")
    selector = SmartFrameSelector()
    selector.process_video(str(video_path), str(phase1_output))
    
    # 3. PHASE 2: SAFE CLEANUP
    # ----------------------------------------------------------------
    print(f"\n[PIPELINE] STEP 2: SAFE CLEANUP")
    consolidator = ScreenshotConsolidator()
    final_output = consolidator.consolidate(phase1_output)
    
    # 4. FINAL REPORT
    # ----------------------------------------------------------------
    print(f"\n{'='*70}")
    print(f"PIPELINE COMPLETE")
    print(f"{'='*70}")
    print(f"Video: {video_id}")
    print(f"Captured: {selector.stats['captured_count']} frames (Paranoid)")
    print(f"Final:    {consolidator.stats['output']} slides (Cleaned)")
    print(f"Output:   {final_output}")
    print(f"{'='*70}")

def _get_video(url_or_path):
    """Download video if URL, else return path."""
    if is_url(url_or_path):
        # Use existing download logic or simplified yt-dlp call
        try:
            print(f"[DOWNLOAD] Downloading {url_or_path}...")
            # We assume yt-dlp is available in path or we use basic subprocess
            # For this master script, let's keep it simple: assume user extracts, 
            # OR if this is the only script, implement download here.
            # I'll implement basic download to 'downloads' folder.
            
            # Note: For robust implementation, this should extract ID and check existing
            from urllib.parse import parse_qs, urlparse
            query = parse_qs(urlparse(url_or_path).query)
            vid_id = query.get("v", [None])[0]
            if not vid_id: 
                vid_id = url_or_path.split("/")[-1].split("?")[0] # Strip ?si=... 
            
            # Additional clean for safety
            vid_id = re.split(r'[?#&]', vid_id)[0]
            
            out_tmpl = f"extracted_videos/{vid_id}/{vid_id}.mp4"
            if Path(out_tmpl).exists():
                print(f"[DOWNLOAD] Found existing: {out_tmpl}")
                return Path(out_tmpl)
                
            cmd = ["yt-dlp", "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best", 
                   "-o", out_tmpl, url_or_path]
            subprocess.run(cmd, check=True)
            return Path(out_tmpl)
        except Exception as e:
            print(f"[ERROR] Download failed: {e}")
            return None
    else:
        return Path(url_or_path)

def is_url(s):
    return s.startswith("http") or "youtu" in s

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python complete_processor.py <video_url_or_path>")
    else:
        run_pipeline(sys.argv[1])
