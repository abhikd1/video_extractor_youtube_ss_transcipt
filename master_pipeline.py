#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Knowledge Machine v3 - Master Pipeline
Zero-loss video knowledge extraction system

Usage:
    python master_pipeline.py --url "https://youtube.com/watch?v=VIDEO_ID"
    python master_pipeline.py --url "VIDEO_URL" --ocr
    python master_pipeline.py --url "VIDEO_URL" --ocr --transcript
"""

import argparse
import time
import json
import sys
import os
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

# --- LOCKED MODE SYSTEM ---
# --- LOCKED MODE SYSTEM ---
MODES = {
    # 1. DEFAULT - Most videos
    "lecture": {
        "fps": 1,
        "change_threshold": 0.01,
        "plateau_threshold": 0.12,
        "dhash_threshold": 3,
        "phash_threshold": 5,
        "crop_margin": 0.18
    },
    
    # 2. BOARD WORK / DERIVATIONS
    "study": {
        "fps": 1,
        "change_threshold": 0.008,
        "plateau_threshold": 0.10,
        "dhash_threshold": 3,
        "phash_threshold": 6,
        "crop_margin": 0.18
        
    },
    
    # 3. PROGRAMMING / CODE
    "code": {
        "fps": 2,
        "change_threshold": 0.005,
        "plateau_threshold": 0.08,
        "dhash_threshold": 2,
        "phash_threshold": 4,
        "crop_margin": 0.18
    },
    
    # 4. ARCHIVAL / PARANOID (Maximum Retention)
    "archive": {
        "fps": 2,
        "change_threshold": 0.004,   # Paranoid sensitivity
        "plateau_threshold": 0.06,
        "dhash_threshold": 0,        # Zero deduplication
        "phash_threshold": 0,
        "crop_margin": 0.00          # FULL SCREEN (No edge deletion)
    },

    # --- EXTENDED MODES ---

    # 5. CONFERENCE TALKS
    "conference": {
        "fps": 1, 
        "change_threshold": 0.009, 
        "plateau_threshold": 0.11, 
        "dhash_threshold": 3, 
        "phash_threshold": 5,
        "crop_margin": 0.18
    },
    
    # 6. WHITEBOARD (FAST)
    "whiteboard_fast": {
        "fps": 2, 
        "change_threshold": 0.007, 
        "plateau_threshold": 0.09, 
        "dhash_threshold": 3, 
        "phash_threshold": 6,
        "crop_margin": 0.18
    },
    
    # 7. UI DEMOS
    "ui_demo": {
        "fps": 2, 
        "change_threshold": 0.006, 
        "plateau_threshold": 0.085, 
        "dhash_threshold": 2, 
        "phash_threshold": 4,
        "crop_margin": 0.18
    },
    
    # 8. DESIGN / FIGMA
    "design": {
        "fps": 1, 
        "change_threshold": 0.007, 
        "plateau_threshold": 0.09, 
        "dhash_threshold": 2, 
        "phash_threshold": 4,
        "crop_margin": 0.18
    },
    
    # 9. MATH HEAVY (alias for 'math')
    "math_dense": {
        "fps": 1, 
        "change_threshold": 0.006, 
        "plateau_threshold": 0.085, 
        "dhash_threshold": 3, 
        "phash_threshold": 6,
        "crop_margin": 0.18
    },
    
    # 10. EXAM REVISION
    "exam_revision": {
        "fps": 2, 
        "change_threshold": 0.009, 
        "plateau_threshold": 0.11, 
        "dhash_threshold": 3, 
        "phash_threshold": 5,
        "crop_margin": 0.18
    },
    
    # 11. YOUTUBE SHORTS
    "shorts": {
        "fps": 3, 
        "change_threshold": 0.01, 
        "plateau_threshold": 0.13, 
        "dhash_threshold": 2, 
        "phash_threshold": 4,
        "crop_margin": 0.0 # Shorts need full frame usually
    },
    
    # 12. OCR PRIORITY
    "ocr_first": {
        "fps": 1, 
        "change_threshold": 0.007, 
        "plateau_threshold": 0.09, 
        "dhash_threshold": 1, 
        "phash_threshold": 3,
        "crop_margin": 0.18
    },
    
    # 13. MINIMUM SLIDES
    "ultra_compact": {
        "fps": 1, 
        "change_threshold": 0.02, 
        "plateau_threshold": 0.15, 
        "dhash_threshold": 4, 
        "phash_threshold": 7,
        "crop_margin": 0.18
    },

    # 14. SCROLLING WHITEBOARD (Full Screen + Continuous)
    "scrolling_whiteboard": {
        "fps": 2, 
        "change_threshold": 0.004,   # Very high sensitivity
        "plateau_threshold": None,   # DISABLE plateau logic (Continuous Stream)
        "dhash_threshold": 3, 
        "phash_threshold": 6,
        "crop_margin": 0.00          # Capture FULL SCREEN (No cropping)
    },

    # 15. HUMAN EYE (Zero Loss + Aggressive Semantic Cleanup)
    "human_eye": {
        "fps": 2, 
        "change_threshold": 0.005, 
        "plateau_threshold": None,   # Continuous (No missed scrolls)
        "dhash_threshold": 15,       # Extreme tolerance
        "phash_threshold": 25,       # Very Aggressive Semantic grouping
        "crop_margin": 0.00          # Full Screen
    },
    
    # 16. MCQ (Ultimate Zero-Loss Mode - User Recommended)
    "mcq": {
        "fps": 2, 
        "change_threshold": 0.004,   # Paranoid sensitivity
        "plateau_threshold": None,   # Continuous (No missed slides/questions)
        "dhash_threshold": 8,        # Smart Human-Eye Deduplication
        "phash_threshold": 12,       # Smart Human-Eye Deduplication
        "crop_margin": 0.00          # FULL SCREEN (No cropping)
    },

    # 17. ULTIMATE SCROLL (The "Goldilocks" Mode: Zero Loss + Robust Cleanup)
    "ultimate_scroll": {
        "fps": 2, 
        "change_threshold": 0.005, 
        "plateau_threshold": None,   # Continuous (Scrolling Support)
        "dhash_threshold": 12,       # Robust Deduplication
        "phash_threshold": 20,       # Robust Semantic Grouping
        "crop_margin": 0.00          # Full Screen
    },

    # 18. PARANOID EXAM MODE (The Forensic Backup - Zero Loss)
    "exam_paranoid": {
        "fps": 3.0, 
        "change_threshold": 0.004, 
        "stability_samples": 1,      # Must at least blink once
        "plateau_threshold": None,
        "dhash_threshold": 3,
        "phash_threshold": 6,
        "ssim_threshold": 0.88,
        "edge_bias": True,
        "max_replace_gap_sec": 8.0,
        "crop_margin": 0.00
    },

    # 19. EXAM STABLE (The "75 Slides" Winner - Human Eye Accuracy)
    "exam_stable": {
        "fps": 2, 
        "change_threshold": 0.008,   # Ignore tiny pixel jitters
        "stability_samples": 2,      # Must be stable for ~1 sec before saving
        "plateau_threshold": None,   # Continuous stream (already filtered by stability)
        "dhash_threshold": 6,       # Stricter for identicals
        "phash_threshold": 10,       # Stricter for identicals
        "ssim_threshold": 0.95,      # High confidence audit for duplicates
        "edge_bias": True,           # Keep the one with most writing/MCQ
        "max_replace_gap_sec": 12.0, # Replace older with newer if info increased
        "crop_margin": 0.00
    },
    
    # 20. EXAM AGGRESSIVE (Maximum Consolidation)
    "exam_aggressive": {
        "fps": 2, 
        "change_threshold": 0.015,    # Ignore cursor blinking and shadows
        "stability_samples": 2,
        "plateau_threshold": None,
        "dhash_threshold": 15,        # Extreme identical-slide merging
        "phash_threshold": 25,        # Extreme identical-slide merging
        "ssim_threshold": 0.85,       # Merge even if not perfectly identical
        "edge_bias": True,
        "max_replace_gap_sec": 15.0,
        "crop_margin": 0.00
    },

    # 21. EXAM FINAL (Global Memory + Zero Redundancy)
    "exam_final": {
        "fps": 2, 
        "change_threshold": 0.01, 
        "stability_samples": 2,
        "plateau_threshold": None,
        "dhash_threshold": 8,         # Fast filter for global cache
        "phash_threshold": 12,        # Accurate filter for global cache
        "ssim_threshold": 0.96,       # High-stakes audit
        "global_dedupe": True,        # ENABLE GLOBAL MEMORY
        "edge_bias": True,
        "max_replace_gap_sec": 20.0,
        "crop_margin": 0.00
    },

    # 22. EXAM BULLETPROOF (Zero Loss + No Repeats + Upgrade Aware)
    "exam_bulletproof": {
        "fps": 3.0,                  # Paranoid capture frequency
        "change_threshold": 0.003,    # Extreme sensitivity for no-loss
        "stability_samples": 2,      # Wait for hand to stop
        "plateau_threshold": None,   # Continuous stream
        "dhash_threshold": 10,       # Stricter filter
        "phash_threshold": 15,       # Stricter filter
        "ssim_threshold": 0.95,      # Strict safety check
        "global_dedupe": False,      # Safer: No global collapse
        "edge_bias": True,           # Keep the version with MOST ink
        "max_replace_gap_sec": 30.0, # Wide temporal window for 1-2-1-2
        "crop_margin": 0.00          # Full screen
    },

    # 23. EXAM BALANCED (The "Midway" Solution: No Loss + Clean Consolidation)
    "exam_balanced": {
        "fps": 2, 
        "change_threshold": 0.007,   # Moderate sensitivity (0.7%)
        "stability_samples": 1,      # Snappy capture (No lost slides)
        "plateau_threshold": None,   # Continuous scroll support
        "dhash_threshold": 8,        # Smart cleanup
        "phash_threshold": 14,       # Smart cleanup
        "ssim_threshold": 0.93,      # Precise duplicate detection
        "global_dedupe": False,      # Stay local for safety
        "edge_bias": True,           # Take the highest-ink version
        "max_replace_gap_sec": 20.0, # Group similar states over 20s
        "crop_margin": 0.00          # Full screen
    },

    # 24. EXAM PRO (The Perfect Professional Balance ~150 Slides)
    "exam_pro": {
        "fps": 2, 
        "change_threshold": 0.01,    # The 1.0% Sweet Spot
        "stability_samples": 2,      # Double-Latch (Kills hand-shake)
        "plateau_threshold": None,   # Continuous
        "dhash_threshold": 10,       # Targeted identical merging
        "phash_threshold": 18,       # Targeted semantic grouping
        "ssim_threshold": 0.90,      # Professional audit
        "global_dedupe": False,
        "edge_bias": True,
        "max_replace_gap_sec": 20.0,
        "crop_margin": 0.00
    },

    # 25. EXAM HUMAN (Human-Filtering Logic: Highest Ink Wins)
    "exam_human": {
        "fps": 3.0,                  # Fast capture to catch "gaps"
        "change_threshold": 0.005,    # High sensitivity for revealed text
        "stability_samples": 0,      # DON'T WAIT. Snap even if human moves.
        "plateau_threshold": None,   # Continuous
        "dhash_threshold": 12,       # Robust merging
        "phash_threshold": 20,       # Robust merging
        "ssim_threshold": 0.92,      # Audit for duplicates
        "global_dedupe": True,       # Search whole video for "Cleanest Board"
        "edge_bias": True,           # Best Version = Highest Ink (No person blocking)
        "max_replace_gap_sec": 0.0,  # Global search enabled
        "crop_margin": 0.00          # Full Screen
    },

    # 26. EXAM HUMAN PLUS (Information-Priority / Human-Blind Mode)
    "exam_human_plus": {
        "fps": 2.0,                  # Fast enough to catch "Peak Ink" gaps
        "change_threshold": 0.02,    # Trigger only if ink (edges) changes by >2%
        "stability_samples": 0,      # Dynamic Peak Latching (Now internal to Phase 1)
        "plateau_threshold": None,   # Continuous
        "dhash_threshold": 10,       # Targeted merging
        "phash_threshold": 20,       # Aggressive merging for 10-10 problem
        "ssim_threshold": 0.85,      # High-quality validation
        "global_dedupe": True,       
        "global_dedupe_window": 120.0, # 2 min context window
        "edge_bias": True,           # Hard-coded to keep Highest Ink
        "min_content_delta": 0.20,   # AGGRESSIVE PROTECTION (20% ink growth = new step)
        "max_replace_gap_sec": 0.0,  
        "crop_margin": 0.00
    },

    # 27. EXAM LATCHING (Stable Phase 1 + Peak-State Phase 2 Latching)
    "exam_latching": {
        "fps": 2, 
        "change_threshold": 0.008, 
        "stability_samples": 2,
        "plateau_threshold": None,
        "dhash_threshold": 6,
        "phash_threshold": 10,
        "ssim_threshold": 0.95,
        "edge_bias": True,
        "continuity_latching": True,  # NEW: Trigger intermediate-ignore logic
        "min_content_delta": 0.40,    # Only keep 40% growth jumps
        "max_replace_gap_sec": 12.0,
        "crop_margin": 0.00
    },

    # 28. EXAM GOLDEN MIDWAY (The Perfect Balance: No Loss + Zero Clutter)
    "exam_golden_midway": {
        "fps": 2, 
        "change_threshold": 0.008, 
        "stability_samples": 2,
        "phash_threshold": 12,        # More tolerant of slight camera jitter
        "ssim_threshold": 0.96,       # Extra safety check
        "edge_bias": True,
        "continuity_latching": True,
        "min_content_delta": 0.60,    # Only save intermediate if content GROWS by 60%
        "global_dedupe": True,        # Final sweep to remove any repeat slides
        "crop_margin": 0.00
    },
    
    # Alias for backward compatibility
    "math": { "fps": 1, "change_threshold": 0.006, "plateau_threshold": 0.085, "dhash_threshold": 3, "phash_threshold": 6, "crop_margin": 0.18 }
}

def resolve_mode(url, cli_mode):
    # 1. User Override
    if cli_mode and cli_mode in MODES:
        return cli_mode, MODES[cli_mode]
    
    # 2. Heuristic/Metadata (Placeholder - simplified for now)
    # (Future: Check title for 'coding', 'math', etc.)
    
    # 3. Default
    return "lecture", MODES["lecture"]


def print_header():
    """Print system header"""
    print("=" * 80)
    print("🧠 KNOWLEDGE MACHINE v3 - ULTIMATE SYSTEM")
    print("=" * 80)
    print("📅 Started:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 80)


def print_phase(phase_num, phase_name):
    """Print phase header"""
    print(f"\n{'─' * 80}")
    print(f"⚡ PHASE {phase_num}: {phase_name}")
    print(f"{'─' * 80}")


def print_stats(stats):
    """Print final statistics"""
    print("\n" + "=" * 80)
    print("📊 EXTRACTION COMPLETE - STATISTICS")
    print("=" * 80)
    print(f"⏱️  Total Time: {stats['total_time']:.1f} seconds")
    print(f"📸 Phase 1 (Raw Frames): {stats['phase1_frames']} frames")
    print(f"🎯 Phase 2 (Final Slides): {stats['phase2_slides']} slides")
    print(f"📉 Reduction Rate: {stats['reduction_rate']:.1f}%")
    if stats.get('ocr_enabled'):
        print(f"📝 OCR Status: ✅ Completed")
    print(f"📁 Output Directory: {stats['output_dir']}")
    print("=" * 80)


def save_report(context, stats):
    """Save execution report as JSON"""
    report_path = context["base"] / "extraction_report.json"
    
    report = {
        "timestamp": datetime.now().isoformat(),
        "video_id": context["base"].name,
        "statistics": stats,
        "output_paths": {
            "video": str(context["video"]),
            "raw_frames": str(context["frames"] / "raw"),
            "final_slides": str(context["frames"] / "final"),
        },
        "system_version": "Knowledge Machine v3.4 (Ultimate)"
    }
    
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    
    print(f"📄 Report saved: {report_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Knowledge Machine v3 - Zero-loss video knowledge extraction",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python master_pipeline.py --url "VIDEO_URL"
  python master_pipeline.py --url "VIDEO_URL" --mode code
  python master_pipeline.py --url "VIDEO_URL" --ocr
        """
    )
    parser.add_argument("--url", required=True, help="YouTube URL or local video path")
    parser.add_argument("--mode", default="lecture", help="Processing mode (lecture, study, code, math, archive)")
    parser.add_argument("--ocr", action="store_true", help="Run OCR on final slides")
    parser.add_argument("--transcript", action="store_true", help="Extract transcript (YouTube only)")
    parser.add_argument("--no-phase1", action="store_true", help="Skip Phase 1 (use existing raw frames)")
    parser.add_argument("--no-phase2", action="store_true", help="Skip Phase 2 (use existing final slides)")
    
    args = parser.parse_args()
    
    # Resolve Mode
    mode_name, mode_config = resolve_mode(args.url, args.mode)
    
    start_time = time.time()
    stats = {}
    stats['mode'] = mode_name
    
    try:
        # Header
        print_header()
        print(f"📹 Input: {args.url}")
        print(f"🎛️  Mode: {mode_name.upper()} (FPS={mode_config['fps']}, Sensitivity={mode_config['change_threshold']})")
        
        # Phase 0: Setup & Download
        print_phase(0, "SETUP & DOWNLOAD")
        context = extract_all(args.url)
        print(f"✅ Video ready: {context['video']}")
        
        # Phase 1: Paranoid Capture
        if not args.no_phase1:
            print_phase(1, f"PARANOID CAPTURE ({mode_name.upper()})")
            raw_frames_dir = run_phase1(context, mode_config)
            
            # Count frames
            raw_frames = list(Path(raw_frames_dir).glob("*.npy"))
            stats['phase1_frames'] = len(raw_frames)
        else:
            print_phase(1, "PARANOID CAPTURE (SKIPPED)")
            raw_frames_dir = context["frames"] / "raw"
            raw_frames = list(Path(raw_frames_dir).glob("*.npy"))
            stats['phase1_frames'] = len(raw_frames)
            print(f"   Using existing {len(raw_frames)} raw frames")
        
        # Phase 2: Ruthless Consolidation
        if not args.no_phase2:
            print_phase(2, f"RUTHLESS CONSOLIDATION ({mode_name.upper()})")
            # Get video FPS for Phase 2 time-aware logic
            import cv2
            cap = cv2.VideoCapture(str(context["video"]))
            video_fps = cap.get(cv2.CAP_PROP_FPS)
            cap.release()
            
            mode_config["video_fps"] = video_fps
            final_slides_dir = run_phase2(raw_frames_dir, mode_config)
            
            # Count slides
            final_slides = list(Path(final_slides_dir).glob("*.png"))
            stats['phase2_slides'] = len(final_slides)
        else:
            print_phase(2, "RUTHLESS CONSOLIDATION (SKIPPED)")
            final_slides_dir = context["frames"] / "final"
            final_slides = list(Path(final_slides_dir).glob("*.png"))
            stats['phase2_slides'] = len(final_slides)
            print(f"   Using existing {len(final_slides)} final slides")
        
        # Calculate reduction rate
        if stats['phase1_frames'] > 0:
            stats['reduction_rate'] = ((stats['phase1_frames'] - stats['phase2_slides']) / stats['phase1_frames']) * 100
        else:
            stats['reduction_rate'] = 0
        
        # Phase 3: OCR (Optional)
        if args.ocr:
            print_phase(3, "OCR TEXT EXTRACTION")
            run_ocr(final_slides_dir)
            stats['ocr_enabled'] = True
        else:
            stats['ocr_enabled'] = False
        
        # Phase 4: Transcript (Optional)
        if args.transcript:
            print_phase(4, "TRANSCRIPT EXTRACTION")
            try:
                from youtube_transcript_api import YouTubeTranscriptApi
                
                # Extract video ID
                if "v=" in args.url:
                    video_id = args.url.split("v=")[-1].split("&")[0]
                else:
                    video_id = args.url.split("/")[-1].split("?")[0]
                
                # Get transcript
                transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
                
                # Save transcript
                transcript_path = context["base"] / "transcript.txt"
                with open(transcript_path, 'w', encoding='utf-8') as f:
                    for entry in transcript_list:
                        f.write(f"[{entry['start']:.2f}s] {entry['text']}\n")
                
                print(f"   ✅ Transcript saved: {transcript_path}")
                stats['transcript_enabled'] = True
                stats['transcript_entries'] = len(transcript_list)
            except Exception as e:
                print(f"   ⚠️  Transcript extraction failed: {e}")
                stats['transcript_enabled'] = False
        else:
            stats['transcript_enabled'] = False
        
        # Calculate total time
        stats['total_time'] = time.time() - start_time
        stats['output_dir'] = str(context["base"])
        
        # Print statistics
        print_stats(stats)
        
        # Save report
        save_report(context, stats)
        
        # Success message
        print("\n✅ KNOWLEDGE MACHINE v3 - COMPLETE!")
        print(f"📁 All files saved to: {context['base']}")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        return 1
    except Exception as e:
        print(f"\n\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
