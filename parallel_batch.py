#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Knowledge Machine v3 - Parallel Batch Processor
Process multiple videos simultaneously with threading

Usage:
    python parallel_batch.py videos.txt
    python parallel_batch.py videos.txt --workers 10
    python parallel_batch.py videos.txt --workers 5 --ocr --transcript
"""

import sys
import os
import argparse
import time
import threading
from pathlib import Path
from datetime import datetime
from queue import Queue
from concurrent.futures import ThreadPoolExecutor, as_completed

if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    sys.stdout.reconfigure(encoding='utf-8')

from extract_all import extract_all
from smart_frame_selector import run_phase1
from screenshot_consolidator import run_phase2
from screenshot_consolidator_aggressive import run_phase2_aggressive
from ocr_processor import run_ocr


# Thread-safe print
print_lock = threading.Lock()

def safe_print(*args, **kwargs):
    """Thread-safe print"""
    with print_lock:
        print(*args, **kwargs)


def process_single_video(url, args, video_num, total_videos):
    """Process a single video (thread-safe)"""
    thread_id = threading.current_thread().name
    start_time = time.time()
    
    try:
        safe_print(f"\n[{thread_id}] 📹 Starting video {video_num}/{total_videos}")
        safe_print(f"[{thread_id}] URL: {url}")
        
        # Phase 0: Setup
        context = extract_all(url)
        safe_print(f"[{thread_id}] ✅ Downloaded")
        
        # Phase 1: Paranoid Capture
        raw_frames_dir = run_phase1(context)
        raw_count = len(list(Path(raw_frames_dir).glob("*.png")))
        safe_print(f"[{thread_id}] ✅ Phase 1: {raw_count} frames")
        
        # Phase 2: Consolidation (use aggressive if specified)
        if args.aggressive:
            final_slides_dir = run_phase2_aggressive(raw_frames_dir)
        else:
            final_slides_dir = run_phase2(raw_frames_dir)
        
        final_count = len(list(Path(final_slides_dir).glob("*.png")))
        safe_print(f"[{thread_id}] ✅ Phase 2: {final_count} slides")
        
        # Phase 3: OCR (optional)
        if args.ocr:
            try:
                run_ocr(final_slides_dir)
                safe_print(f"[{thread_id}] ✅ OCR complete")
            except Exception as e:
                safe_print(f"[{thread_id}] ⚠️  OCR failed: {e}")
        
        # Phase 4: Transcript (optional)
        if args.transcript:
            try:
                from youtube_transcript_api import YouTubeTranscriptApi
                
                if "v=" in url:
                    video_id = url.split("v=")[-1].split("&")[0]
                else:
                    video_id = url.split("/")[-1].split("?")[0]
                
                transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
                transcript = transcript_list.find_transcript(['en', 'hi', 'auto'])
                transcript_data = transcript.fetch()
                
                transcript_path = context["base"] / "transcript.txt"
                with open(transcript_path, 'w', encoding='utf-8') as f:
                    for entry in transcript_data:
                        f.write(f"[{entry['start']:.2f}s] {entry['text']}\n")
                
                safe_print(f"[{thread_id}] ✅ Transcript saved")
            except Exception as e:
                safe_print(f"[{thread_id}] ⚠️  Transcript failed: {e}")
        
        elapsed = time.time() - start_time
        
        safe_print(f"[{thread_id}] ✅ COMPLETE - {raw_count}→{final_count} slides ({elapsed:.1f}s)")
        
        return {
            'url': url,
            'status': 'success',
            'raw_frames': raw_count,
            'final_slides': final_count,
            'time': elapsed,
            'output_dir': str(context['base']),
            'thread': thread_id
        }
        
    except Exception as e:
        elapsed = time.time() - start_time
        safe_print(f"[{thread_id}] ❌ FAILED: {e}")
        
        return {
            'url': url,
            'status': 'failed',
            'error': str(e),
            'time': elapsed,
            'thread': thread_id
        }


def main():
    parser = argparse.ArgumentParser(
        description="Knowledge Machine v3 - Parallel Batch Processor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process with 5 parallel workers
  python parallel_batch.py videos.txt --workers 5
  
  # Process with 10 parallel workers + OCR
  python parallel_batch.py videos.txt --workers 10 --ocr
  
  # Use aggressive consolidation
  python parallel_batch.py videos.txt --workers 10 --aggressive
  
  # Full processing with all features
  python parallel_batch.py videos.txt --workers 10 --ocr --transcript --aggressive

videos.txt format (one URL per line):
  https://youtube.com/watch?v=VIDEO_ID_1
  https://youtube.com/watch?v=VIDEO_ID_2
  https://youtube.com/watch?v=VIDEO_ID_3
  ...
        """
    )
    parser.add_argument("video_list", help="Text file with video URLs (one per line)")
    parser.add_argument("--workers", type=int, default=3, help="Number of parallel workers (default: 3)")
    parser.add_argument("--ocr", action="store_true", help="Run OCR on final slides")
    parser.add_argument("--transcript", action="store_true", help="Extract transcripts")
    parser.add_argument("--aggressive", action="store_true", help="Use aggressive consolidation (fewer slides)")
    parser.add_argument("--continue-on-error", action="store_true", help="Continue processing if a video fails")
    
    args = parser.parse_args()
    
    # Validate workers
    if args.workers < 1:
        print("❌ Error: Workers must be at least 1")
        return 1
    
    if args.workers > 20:
        print("⚠️  Warning: More than 20 workers may cause issues")
        response = input("Continue? (y/n): ")
        if response.lower() != 'y':
            return 1
    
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
    print("🧠 KNOWLEDGE MACHINE v3 - PARALLEL BATCH PROCESSOR")
    print("=" * 80)
    print(f"📋 Video list: {args.video_list}")
    print(f"📊 Total videos: {len(urls)}")
    print(f"⚙️  Parallel workers: {args.workers}")
    print(f"🎯 Consolidation: {'Aggressive (fewer slides)' if args.aggressive else 'Original (conservative)'}")
    print(f"🔧 OCR: {'Enabled' if args.ocr else 'Disabled'}")
    print(f"📝 Transcript: {'Enabled' if args.transcript else 'Disabled'}")
    print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Process videos in parallel
    batch_start = time.time()
    results = []
    
    with ThreadPoolExecutor(max_workers=args.workers, thread_name_prefix="Worker") as executor:
        # Submit all tasks
        futures = {
            executor.submit(process_single_video, url, args, i+1, len(urls)): url 
            for i, url in enumerate(urls)
        }
        
        # Collect results as they complete
        for future in as_completed(futures):
            url = futures[future]
            try:
                result = future.result()
                results.append(result)
                
                if result['status'] == 'failed' and not args.continue_on_error:
                    safe_print("\n⚠️  Stopping batch processing due to error")
                    safe_print("   Use --continue-on-error to continue on failures")
                    # Cancel remaining tasks
                    for f in futures:
                        f.cancel()
                    break
            except Exception as e:
                safe_print(f"\n❌ Unexpected error processing {url}: {e}")
                results.append({
                    'url': url,
                    'status': 'failed',
                    'error': str(e),
                    'time': 0
                })
    
    # Summary
    batch_time = time.time() - batch_start
    success_count = sum(1 for r in results if r['status'] == 'success')
    failed_count = sum(1 for r in results if r['status'] == 'failed')
    
    print("\n" + "=" * 80)
    print("📊 BATCH PROCESSING COMPLETE")
    print("=" * 80)
    print(f"⏱️  Total time: {batch_time:.1f} seconds ({batch_time/60:.1f} minutes)")
    print(f"⚡ Parallel workers: {args.workers}")
    print(f"✅ Successful: {success_count}/{len(urls)}")
    print(f"❌ Failed: {failed_count}/{len(urls)}")
    
    if success_count > 0:
        avg_time = sum(r['time'] for r in results if r['status'] == 'success') / success_count
        total_frames = sum(r['raw_frames'] for r in results if r['status'] == 'success')
        total_slides = sum(r['final_slides'] for r in results if r['status'] == 'success')
        print(f"📈 Average time per video: {avg_time:.1f}s")
        print(f"📸 Total frames captured: {total_frames}")
        print(f"🎯 Total final slides: {total_slides}")
        print(f"📉 Overall reduction: {((total_frames - total_slides) / total_frames * 100):.1f}%")
    
    print("=" * 80)
    
    # Detailed results
    if success_count > 0:
        print("\n✅ SUCCESSFUL EXTRACTIONS:")
        print(f"{'Thread':<10} {'Frames':<8} {'Slides':<8} {'Time':<8} {'Output'}")
        print("-" * 80)
        for r in results:
            if r['status'] == 'success':
                print(f"{r['thread']:<10} {r['raw_frames']:<8} {r['final_slides']:<8} {r['time']:<8.1f} {r['output_dir']}")
    
    if failed_count > 0:
        print("\n❌ FAILED EXTRACTIONS:")
        for r in results:
            if r['status'] == 'failed':
                print(f"   {r['url']}")
                print(f"      Error: {r.get('error', 'Unknown error')}")
    
    print("\n" + "=" * 80)
    
    # Save summary report
    summary_path = Path("batch_summary.txt")
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write(f"Batch Processing Summary\n")
        f.write(f"========================\n\n")
        f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Total videos: {len(urls)}\n")
        f.write(f"Successful: {success_count}\n")
        f.write(f"Failed: {failed_count}\n")
        f.write(f"Total time: {batch_time:.1f}s\n")
        f.write(f"Workers: {args.workers}\n\n")
        
        f.write("Successful extractions:\n")
        for r in results:
            if r['status'] == 'success':
                f.write(f"  {r['raw_frames']} → {r['final_slides']} slides | {r['time']:.1f}s | {r['output_dir']}\n")
        
        if failed_count > 0:
            f.write("\nFailed extractions:\n")
            for r in results:
                if r['status'] == 'failed':
                    f.write(f"  {r['url']}\n")
                    f.write(f"    Error: {r.get('error', 'Unknown')}\n")
    
    print(f"📄 Summary saved to: {summary_path}")
    
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
