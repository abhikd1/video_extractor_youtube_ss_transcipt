#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Knowledge Machine v3 - Sequential Batch Processor
Memory-efficient batch processing for low-RAM systems

Perfect for:
- Systems with limited RAM (< 8GB free)
- Sequential processing (one video at a time)
- Reliable, predictable memory usage

Usage:
    python sequential_batch.py videos.txt
    python sequential_batch.py videos.txt --aggressive
    python sequential_batch.py videos.txt --ocr --transcript
"""

import sys
import os
import argparse
import time
from pathlib import Path
from datetime import datetime
import gc  # Garbage collector for memory management

if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    sys.stdout.reconfigure(encoding='utf-8')

from extract_all import extract_all
from smart_frame_selector import run_phase1
from screenshot_consolidator import run_phase2
from screenshot_consolidator_aggressive import run_phase2_aggressive
from ocr_processor import run_ocr


def process_video(url, args, video_num, total_videos):
    """Process a single video with memory cleanup"""
    print("\n" + "=" * 80)
    print(f"📹 VIDEO {video_num}/{total_videos}")
    print("=" * 80)
    print(f"URL: {url}")
    print(f"Started: {datetime.now().strftime('%H:%M:%S')}")
    print(f"Memory: Optimized for low-RAM systems")
    print("=" * 80)
    
    start_time = time.time()
    
    try:
        # Phase 0: Setup
        print("\n⚡ PHASE 0: Setup & Download")
        context = extract_all(url)
        print(f"   ✅ Video ready: {context['video']}")
        
        # Phase 1: Paranoid Capture
        print("\n⚡ PHASE 1: Paranoid Capture")
        raw_frames_dir = run_phase1(context)
        raw_count = len(list(Path(raw_frames_dir).glob("*.png")))
        print(f"   ✅ Captured {raw_count} frames")
        
        # Force garbage collection to free memory
        gc.collect()
        
        # Phase 2: Consolidation
        print("\n⚡ PHASE 2: Consolidation")
        if args.aggressive:
            print("   Mode: Aggressive (fewer slides)")
            final_slides_dir = run_phase2_aggressive(raw_frames_dir)
        else:
            print("   Mode: Original (conservative)")
            final_slides_dir = run_phase2(raw_frames_dir)
        
        final_count = len(list(Path(final_slides_dir).glob("*.png")))
        reduction = ((raw_count - final_count) / raw_count * 100) if raw_count > 0 else 0
        print(f"   ✅ Saved {final_count} slides ({reduction:.1f}% reduction)")
        
        # Force garbage collection
        gc.collect()
        
        # Phase 3: OCR (optional)
        if args.ocr:
            print("\n⚡ PHASE 3: OCR")
            try:
                run_ocr(final_slides_dir)
                print(f"   ✅ OCR complete")
            except Exception as e:
                print(f"   ⚠️  OCR failed: {e}")
        
        # Phase 4: Transcript (optional)
        if args.transcript:
            print("\n⚡ PHASE 4: Transcript")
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
                
                print(f"   ✅ Transcript saved ({len(transcript_data)} entries)")
            except Exception as e:
                print(f"   ⚠️  Transcript failed: {e}")
        
        elapsed = time.time() - start_time
        
        print("\n" + "-" * 80)
        print(f"✅ COMPLETE - {raw_count} → {final_count} slides in {elapsed:.1f}s")
        print(f"📁 Output: {context['base']}")
        print("-" * 80)
        
        # Final memory cleanup
        gc.collect()
        
        return {
            'url': url,
            'status': 'success',
            'raw_frames': raw_count,
            'final_slides': final_count,
            'reduction': reduction,
            'time': elapsed,
            'output_dir': str(context['base'])
        }
        
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"\n❌ FAILED: {e}")
        print(f"Time: {elapsed:.1f}s")
        
        # Cleanup on error
        gc.collect()
        
        return {
            'url': url,
            'status': 'failed',
            'error': str(e),
            'time': elapsed
        }


def main():
    parser = argparse.ArgumentParser(
        description="Knowledge Machine v3 - Sequential Batch Processor (Memory-Efficient)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic batch processing
  python sequential_batch.py videos.txt
  
  # With aggressive consolidation (fewer slides)
  python sequential_batch.py videos.txt --aggressive
  
  # Full processing
  python sequential_batch.py videos.txt --aggressive --ocr --transcript
  
  # Continue on errors
  python sequential_batch.py videos.txt --continue-on-error

videos.txt format (one URL per line):
  https://youtube.com/watch?v=VIDEO_ID_1
  https://youtube.com/watch?v=VIDEO_ID_2
  # Comments start with #
        """
    )
    parser.add_argument("video_list", help="Text file with video URLs (one per line)")
    parser.add_argument("--aggressive", action="store_true", help="Use aggressive consolidation (fewer slides)")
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
    print("🧠 KNOWLEDGE MACHINE v3 - SEQUENTIAL BATCH PROCESSOR")
    print("=" * 80)
    print(f"📋 Video list: {args.video_list}")
    print(f"📊 Total videos: {len(urls)}")
    print(f"💾 Processing: Sequential (memory-efficient)")
    print(f"🎯 Consolidation: {'Aggressive (fewer slides)' if args.aggressive else 'Original (conservative)'}")
    print(f"🔧 OCR: {'Enabled' if args.ocr else 'Disabled'}")
    print(f"📝 Transcript: {'Enabled' if args.transcript else 'Disabled'}")
    print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Process videos sequentially
    batch_start = time.time()
    results = []
    
    for i, url in enumerate(urls, 1):
        result = process_video(url, args, i, len(urls))
        results.append(result)
        
        if result['status'] == 'failed' and not args.continue_on_error:
            print("\n⚠️  Stopping batch processing due to error")
            print("   Use --continue-on-error to continue on failures")
            break
        
        # Progress indicator
        completed = i
        remaining = len(urls) - i
        if remaining > 0:
            avg_time = sum(r['time'] for r in results if r['status'] == 'success') / max(1, sum(1 for r in results if r['status'] == 'success'))
            est_remaining = avg_time * remaining
            print(f"\n📊 Progress: {completed}/{len(urls)} complete, ~{est_remaining/60:.1f} min remaining")
    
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
    
    if success_count > 0:
        avg_time = sum(r['time'] for r in results if r['status'] == 'success') / success_count
        total_frames = sum(r['raw_frames'] for r in results if r['status'] == 'success')
        total_slides = sum(r['final_slides'] for r in results if r['status'] == 'success')
        avg_reduction = sum(r['reduction'] for r in results if r['status'] == 'success') / success_count
        
        print(f"📈 Average time per video: {avg_time:.1f}s")
        print(f"📸 Total frames captured: {total_frames}")
        print(f"🎯 Total final slides: {total_slides}")
        print(f"📉 Average reduction: {avg_reduction:.1f}%")
    
    print("=" * 80)
    
    # Detailed results
    if success_count > 0:
        print("\n✅ SUCCESSFUL EXTRACTIONS:")
        print(f"{'#':<4} {'Frames':<8} {'Slides':<8} {'Reduction':<10} {'Time':<8} {'Output'}")
        print("-" * 80)
        for i, r in enumerate(results, 1):
            if r['status'] == 'success':
                print(f"{i:<4} {r['raw_frames']:<8} {r['final_slides']:<8} {r['reduction']:<10.1f} {r['time']:<8.1f} {r['output_dir']}")
    
    if failed_count > 0:
        print("\n❌ FAILED EXTRACTIONS:")
        for i, r in enumerate(results, 1):
            if r['status'] == 'failed':
                print(f"  {i}. {r['url']}")
                print(f"     Error: {r.get('error', 'Unknown error')}")
    
    print("\n" + "=" * 80)
    
    # Save summary report
    summary_path = Path("batch_summary.txt")
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write(f"Knowledge Machine v3 - Batch Processing Summary\n")
        f.write(f"=" * 60 + "\n\n")
        f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Mode: Sequential (memory-efficient)\n")
        f.write(f"Consolidation: {'Aggressive' if args.aggressive else 'Original'}\n")
        f.write(f"Total videos: {len(urls)}\n")
        f.write(f"Successful: {success_count}\n")
        f.write(f"Failed: {failed_count}\n")
        f.write(f"Total time: {batch_time:.1f}s ({batch_time/60:.1f} min)\n\n")
        
        if success_count > 0:
            f.write(f"Statistics:\n")
            f.write(f"  Average time: {avg_time:.1f}s per video\n")
            f.write(f"  Total frames: {total_frames}\n")
            f.write(f"  Total slides: {total_slides}\n")
            f.write(f"  Average reduction: {avg_reduction:.1f}%\n\n")
        
        f.write("Successful extractions:\n")
        for i, r in enumerate(results, 1):
            if r['status'] == 'success':
                f.write(f"  {i}. {r['raw_frames']} → {r['final_slides']} slides ({r['reduction']:.1f}%) | {r['time']:.1f}s\n")
                f.write(f"     {r['output_dir']}\n")
        
        if failed_count > 0:
            f.write("\nFailed extractions:\n")
            for i, r in enumerate(results, 1):
                if r['status'] == 'failed':
                    f.write(f"  {i}. {r['url']}\n")
                    f.write(f"     Error: {r.get('error', 'Unknown')}\n")
    
    print(f"📄 Summary saved to: {summary_path}")
    
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
