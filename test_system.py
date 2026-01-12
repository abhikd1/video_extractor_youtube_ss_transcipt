"""
QUICK TEST - Verify Three-Phase System
========================================

This script tests the new three-phase system on an existing video extraction.
"""

import sys
from pathlib import Path


def test_system():
    """Test the three-phase system."""
    
    print("\n" + "="*80)
    print("QUICK TEST - THREE-PHASE SEMANTIC SLIDE EXTRACTION")
    print("="*80)
    print("")
    
    # Find a video with existing Phase 1 output
    extracted_dir = Path("extracted_videos")
    
    if not extracted_dir.exists():
        print("[ERROR] extracted_videos directory not found")
        return False
    
    # Look for videos with screenshots_smart
    test_videos = []
    for video_dir in extracted_dir.iterdir():
        if video_dir.is_dir():
            screenshots_smart = video_dir / "screenshots_smart"
            if screenshots_smart.exists():
                frame_count = len(list(screenshots_smart.glob("frame_*.jpg")))
                if frame_count > 0:
                    test_videos.append((video_dir.name, frame_count))
    
    if not test_videos:
        print("[ERROR] No videos with Phase 1 output found")
        return False
    
    print(f"Found {len(test_videos)} videos with Phase 1 output:")
    for idx, (video_id, frame_count) in enumerate(test_videos[:5], 1):
        print(f"  {idx}. {video_id} ({frame_count} frames)")
    print("")
    
    # Use the first video for testing
    test_video_id = test_videos[0][0]
    test_frame_count = test_videos[0][1]
    
    print(f"Testing with: {test_video_id} ({test_frame_count} frames)")
    print("")
    
    # Run the pipeline
    try:
        from master_pipeline import run_pipeline
        
        result = run_pipeline(test_video_id, skip_phase1=True)
        
        if result is None:
            print("[ERROR] Pipeline failed")
            return False
        
        print("\n" + "="*80)
        print("TEST RESULT: SUCCESS")
        print("="*80)
        print("")
        print("The three-phase system is working correctly!")
        print("")
        print("Next steps:")
        print("1. Review the final slides in:")
        print(f"   {result['phase2']['output_dir']}")
        print("")
        print("2. Check the reports:")
        print(f"   - Phase 1.5: {result['phase15']['output_dir']}/semantic_report.txt")
        print(f"   - Phase 2:   {result['phase2']['output_dir']}/final_report.txt")
        print("")
        print("3. Validate the output:")
        print("   - Are there 10-30 slides? (Typical for 20-60 min lecture)")
        print("   - Are all slides final-state? (No intermediate writing)")
        print("   - Are there any duplicates?")
        print("")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_system()
    sys.exit(0 if success else 1)
