#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Knowledge Machine v3 - Batch Processor
Process multiple videos from a list

Usage:
    python batch_processor.py videos.txt
    python batch_processor.py videos.txt --ocr
    python batch_processor.py videos.txt --ocr --transcript
"""

import sys
import os
import argparse
import time
from pathlib import Path
from datetime import datetime

# Fix Windows console encoding
if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    sys.stdout.reconfigure(encoding='utf-8')

from extract_all import extract_all
from smart_frame_selector import run_phase1
from screenshot_consolidator import run_phase2
from ocr_processor import run_ocr


def process_video(url, args, video_num, total_videos):
    """Process a single video"""
    print("\n" + "=" * 80)
    print(f"📹 VIDEO {video_num}/{total_videos}")
    print("=" * 80)
    print(f"URL: {url}")
    print(f"Started: {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 80)
    
    start_time = time.time()
    
    try:
        # Phase 0: Setup
        print("\n⚡ PHASE 0: Setup & Download")
        context = extract_all(url)
        print(f"   ✅ Video ready")
        
        # Phase 1: Paranoid Capture
        print("\n⚡ PHASE 1: Paranoid Capture")
        raw_frames_dir = run_phase1(context)
        raw_count = len(list(Path(raw_frames_dir).glob("*.png")))
        
        # Phase 2: Consolidation
        print("\n⚡ PHASE 2: Consolidation")
        final_slides_dir = run_phase2(raw_frames_dir)
        final_count = len(list(Path(final_slides_dir).glob("*.png")))
        
        # Phase 3: OCR (optional)
        if args.ocr:
            print("\n⚡ PHASE 3: OCR")
            run_ocr(final_slides_dir)
        
        # Phase 4: Transcript (optional)
        if args.transcript:
            print("\n⚡ PHASE 4: Transcript")
            try:
                from youtube_transcript_api import YouTubeTranscriptApi
                
                if "v=" in url:
                    video_id = url.split("v=")[-1].split("&")[0]
                else:
                    video_id = url.split("/")[-1].split("?")[0]
                
                transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
                transcript_path = context["base"] / "transcript.txt"
                
                with open(transcript_path, 'w', encoding='utf-8') as f:
                    for entry in transcript_list:
                        f.write(f"[{entry['start']:.2f}s] {entry['text']}\n")
                
                print(f"   ✅ Transcript saved")
            except Exception as e:
                print(f"   ⚠️  Transcript failed: {e}")
        
        elapsed = time.time() - start_time
        
        print("\n" + "-" * 80)
        print(f"✅ COMPLETE - {raw_count} frames → {final_count} slides ({elapsed:.1f}s)")
        print(f"📁 Output: {context['base']}")
        print("-" * 80)
        
        return {
            'url': url,
            'status': 'success',
            'raw_frames': raw_count,
            'final_slides': final_count,
            'time': elapsed,
            'output_dir': str(context['base'])
        }
        
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"\n❌ FAILED: {e}")
        print(f"Time: {elapsed:.1f}s")
        
        return {
            'url': url,
            'status': 'failed',
            'error': str(e),
            'time': elapsed
        }


def main():
    parser = argparse.ArgumentParser(
        description="Knowledge Machine v3 - Batch Processor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python batch_processor.py videos.txt
  python batch_processor.py videos.txt --ocr
  python batch_processor.py videos.txt --ocr --transcript

videos.txt format (one URL per line):
  https://youtube.com/watch?v=VIDEO_ID_1
  https://youtube.com/watch?v=VIDEO_ID_2
  https://youtube.com/watch?v=VIDEO_ID_3
        """
    )
    parser.add_argument("video_list", help="Text file with video URLs (one per line)")
    parser.add_argument("--ocr", action="store_true", help="Run OCR on final slides")
    parser.add_argument("--transcript", action="store_true", help="Extract transcripts")
    parser.add_argument("--continue-on-error", action="store_true", help="Continue processing if a video fails")
    
    args = parser.parse_args()
    
    # Read video list
    video_list_path = Path(args.video_list)
    if not video_list_path.exists():
        print(f"❌ Error: File not found: {args.video_list}")
        return 1
    
    with open(video_list_path, 'r', encoding='utf-8') as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    
    if not urls:
        print(f"❌ Error: No URLs found in {args.video_list}")
        return 1
    
    # Header
    print("=" * 80)
    print("🧠 KNOWLEDGE MACHINE v3 - BATCH PROCESSOR")
    print("=" * 80)
    print(f"📋 Video list: {args.video_list}")
    print(f"📊 Total videos: {len(urls)}")
    print(f"🔧 OCR: {'Enabled' if args.ocr else 'Disabled'}")
    print(f"📝 Transcript: {'Enabled' if args.transcript else 'Disabled'}")
    print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Process videos
    batch_start = time.time()
    results = []
    
    for i, url in enumerate(urls, 1):
        result = process_video(url, args, i, len(urls))
        results.append(result)
        
        if result['status'] == 'failed' and not args.continue_on_error:
            print("\n⚠️  Stopping batch processing due to error")
            print("   Use --continue-on-error to continue on failures")
            break
    
    # Summary
    batch_time = time.time() - batch_start
    success_count = sum(1 for r in results if r['status'] == 'success')
    failed_count = sum(1 for r in results if r['status'] == 'failed')
    
    print("\n" + "=" * 80)
    print("📊 BATCH PROCESSING COMPLETE")
    print("=" * 80)
    print(f"⏱️  Total time: {batch_time:.1f} seconds ({batch_time/60:.1f} minutes)")
    print(f"✅ Successful: {success_count}/{len(urls)}")
    print(f"❌ Failed: {failed_count}/{len(urls)}")
    print("=" * 80)
    
    # Detailed results
    if success_count > 0:
        print("\n✅ SUCCESSFUL EXTRACTIONS:")
        for r in results:
            if r['status'] == 'success':
                print(f"   {r['raw_frames']:4d} → {r['final_slides']:3d} slides | {r['time']:6.1f}s | {r['output_dir']}")
    
    if failed_count > 0:
        print("\n❌ FAILED EXTRACTIONS:")
        for r in results:
            if r['status'] == 'failed':
                print(f"   {r['url']}")
                print(f"      Error: {r['error']}")
    
    print("\n" + "=" * 80)
    
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
