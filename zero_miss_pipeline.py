"""
ZERO-MISS COMPLETE PIPELINE
============================

Runs both phases:
1. ZERO-MISS PARANOID CAPTURE (100-250 screenshots)
2. SAFE REDUNDANCY CLEANUP (30-80 final screenshots)

GOAL:
"You should NEVER need to watch the video.
The screenshots should be your COMPLETE memory."

VALIDATION:
"If I studied ONLY these screenshots for an exam,
would I feel something is missing?"
→ If YES: SYSTEM FAILED
→ If NO: SYSTEM SUCCEEDED
"""

import sys
from pathlib import Path
import time


def run_zero_miss_pipeline(video_path):
    """
    Run the complete ZERO-MISS pipeline.
    
    Args:
        video_path: Path to video file
    
    Returns:
        dict: Results from both phases
    """
    video_path = Path(video_path)
    
    if not video_path.exists():
        print(f"[ERROR] Video not found: {video_path}")
        return None
    
    # Determine output directory
    video_id = video_path.stem
    base_dir = Path("extracted_videos") / video_id
    base_dir.mkdir(parents=True, exist_ok=True)
    
    phase1_output = base_dir / "screenshots_paranoid"
    
    print(f"\n{'='*80}")
    print(f"ZERO-MISS COMPLETE PIPELINE")
    print(f"{'='*80}")
    print(f"Video: {video_path.name}")
    print(f"Output: {base_dir}")
    print(f"")
    
    # ========================================================================
    # PHASE 1: ZERO-MISS PARANOID CAPTURE
    # ========================================================================
    
    print(f"PHASE 1: ZERO-MISS PARANOID CAPTURE")
    print(f"-" * 80)
    print(f"Strategy: Capture EVERYTHING (like a paranoid student)")
    print(f"Expected: 100-250 screenshots for 15-20 min video")
    print(f"")
    
    start_time = time.time()
    
    try:
        from zero_miss_capture import ZeroMissCapture
        
        capturer = ZeroMissCapture()
        phase1_result = capturer.process_video(str(video_path), str(phase1_output))
        
        if phase1_result is None:
            print("[ERROR] Phase 1 failed")
            return None
        
        phase1_time = time.time() - start_time
        print(f"[OK] Phase 1 completed in {phase1_time:.1f}s")
        print(f"")
        
    except Exception as e:
        print(f"[ERROR] Phase 1 failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    # ========================================================================
    # PHASE 2: SAFE REDUNDANCY CLEANUP
    # ========================================================================
    
    print(f"PHASE 2: SAFE REDUNDANCY CLEANUP")
    print(f"-" * 80)
    print(f"Strategy: ONLY remove PROVEN redundancy")
    print(f"If uncertain → KEEP BOTH")
    print(f"Expected: 30-80 final screenshots")
    print(f"")
    
    start_time = time.time()
    
    try:
        from safe_cleanup import SafeCleanup
        
        cleanup = SafeCleanup()
        phase2_result = cleanup.process(phase1_result["output_dir"])
        
        if phase2_result is None:
            print("[ERROR] Phase 2 failed")
            return None
        
        phase2_time = time.time() - start_time
        print(f"[OK] Phase 2 completed in {phase2_time:.1f}s")
        print(f"")
        
    except Exception as e:
        print(f"[ERROR] Phase 2 failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    # ========================================================================
    # FINAL SUMMARY
    # ========================================================================
    
    print(f"{'='*80}")
    print(f"PIPELINE COMPLETE - FINAL SUMMARY")
    print(f"{'='*80}")
    print(f"")
    
    print(f"PHASE BREAKDOWN:")
    print(f"  Phase 1 (Paranoid):  {phase1_result['stats']['screenshots_taken']} screenshots")
    print(f"  Phase 2 (Cleanup):   {phase2_result['stats']['output_screenshots']} screenshots")
    print(f"")
    
    print(f"REDUCTION:")
    reduction = phase1_result['stats']['screenshots_taken'] - phase2_result['stats']['output_screenshots']
    reduction_pct = (reduction / phase1_result['stats']['screenshots_taken']) * 100
    print(f"  Removed: {reduction} screenshots ({reduction_pct:.1f}% reduction)")
    print(f"  Kept:    {phase2_result['stats']['output_screenshots']} screenshots")
    print(f"")
    
    print(f"OUTPUT LOCATIONS:")
    print(f"  Phase 1: {phase1_result['output_dir']}")
    print(f"  Phase 2: {phase2_result['output_dir']}")
    print(f"")
    
    # VALIDATION
    final_count = phase2_result['stats']['output_screenshots']
    
    print(f"VALIDATION:")
    print(f"  Final screenshots: {final_count}")
    print(f"")
    print(f"  HUMAN VALIDATION CHECK:")
    print(f"  Ask yourself:")
    print(f"    'If I studied ONLY these {final_count} screenshots for an exam,")
    print(f"     would I feel something is missing?'")
    print(f"")
    print(f"  If YES → System FAILED (information was lost)")
    print(f"  If NO  → System SUCCEEDED (complete memory captured)")
    print(f"")
    print(f"  Review screenshots in: {phase2_result['output_dir']}")
    print(f"")
    
    return {
        "phase1": phase1_result,
        "phase2": phase2_result,
        "video_id": video_id,
        "base_dir": str(base_dir)
    }


def main():
    """Main entry point."""
    
    if len(sys.argv) < 2:
        print("Usage: python zero_miss_pipeline.py <video_path>")
        print("")
        print("Examples:")
        print("  python zero_miss_pipeline.py video.mp4")
        print("  python zero_miss_pipeline.py extracted_videos/VIDEO_ID/video.mp4")
        print("")
        return
    
    video_path = sys.argv[1]
    
    result = run_zero_miss_pipeline(video_path)
    
    if result is None:
        print("[ERROR] Pipeline failed")
        sys.exit(1)
    else:
        print("[SUCCESS] Pipeline completed successfully")
        print(f"")
        print(f"Next steps:")
        print(f"1. Review final screenshots in: {result['phase2']['output_dir']}")
        print(f"2. Validate: 'Do these screenshots contain ALL information?'")
        print(f"3. If anything is missing → Report as bug")
        print(f"")
        sys.exit(0)


if __name__ == "__main__":
    main()
