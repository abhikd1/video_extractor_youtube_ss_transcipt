"""
QUICK TEST - TWO-PHASE CONSOLIDATION SYSTEM

This script demonstrates the consolidation system on existing screenshots.
"""

from screenshot_consolidator import ScreenshotConsolidator
from pathlib import Path
import sys


def test_consolidation(screenshots_dir):
    """Test consolidation on a directory of screenshots."""
    
    screenshots_dir = Path(screenshots_dir)
    
    if not screenshots_dir.exists():
        print(f"ERROR: Directory not found: {screenshots_dir}")
        return
    
    # Count existing screenshots
    existing_frames = list(screenshots_dir.glob("frame_*.jpg"))
    
    if not existing_frames:
        print(f"ERROR: No screenshots found in: {screenshots_dir}")
        return
    
    print(f"\n{'='*70}")
    print(f"TESTING TWO-PHASE CONSOLIDATION SYSTEM")
    print(f"{'='*70}\n")
    print(f"Source: {screenshots_dir}")
    print(f"Found {len(existing_frames)} screenshots\n")
    
    # Run consolidation
    consolidator = ScreenshotConsolidator()
    result = consolidator.consolidate(screenshots_dir)
    
    if result:
        print(f"\n{'='*70}")
        print(f"TEST COMPLETE - RESULTS SUMMARY")
        print(f"{'='*70}\n")
        
        stats = result['stats']
        
        print(f"STATISTICS:")
        print(f"   Original screenshots:  {stats['total_screenshots']}")
        print(f"   Redundant removed:     {stats['redundant_removed']}")
        print(f"   Final unique:          {stats['final_count']}")
        print(f"   Reduction rate:        {(stats['redundant_removed']/stats['total_screenshots']*100):.1f}%")
        
        print(f"\nOUTPUT LOCATIONS:")
        print(f"   Phase 1 (Original):    {screenshots_dir}")
        print(f"   Phase 2 (Consolidated): {result['output_dir']}")
        
        print(f"\nREPORTS:")
        output_dir = Path(result['output_dir'])
        print(f"   JSON Report:  {output_dir / 'consolidation_report.json'}")
        print(f"   Text Report:  {output_dir / 'consolidation_report.txt'}")
        
        print(f"\nNEXT STEPS:")
        print(f"   1. Review consolidation_report.txt to see what was removed")
        print(f"   2. Compare original vs consolidated directories")
        print(f"   3. Use consolidated screenshots for your study materials")
        
        print(f"\n{'='*70}\n")
    else:
        print(f"\nERROR: Consolidation failed!")


def main():
    """CLI interface for testing."""
    
    print("\n" + "="*70)
    print("TWO-PHASE CONSOLIDATION SYSTEM - TEST SCRIPT")
    print("Tests Phase 2 consolidation on existing Phase 1 screenshots")
    print("="*70 + "\n")
    
    if len(sys.argv) < 2:
        print("USAGE:")
        print("  python test_consolidation.py <screenshots_directory>")
        print("\nEXAMPLE:")
        print('  python test_consolidation.py "extracted_videos/ABC123/screenshots_smart"')
        print("\nOR: Test on most recent extraction")
        
        # Find most recent extraction
        extracted_videos = Path("extracted_videos")
        if extracted_videos.exists():
            video_dirs = sorted(extracted_videos.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True)
            
            for video_dir in video_dirs:
                screenshots_dir = video_dir / "screenshots_smart"
                if screenshots_dir.exists():
                    print(f"\nFound recent extraction: {screenshots_dir}")
                    
                    response = input("\nTest on this directory? (y/n): ").strip().lower()
                    if response == 'y':
                        test_consolidation(screenshots_dir)
                    return
            
            print("\nERROR: No screenshots_smart directories found in extracted_videos/")
        else:
            print("\nERROR: No extracted_videos directory found")
        
        return
    
    screenshots_dir = sys.argv[1]
    test_consolidation(screenshots_dir)


if __name__ == "__main__":
    main()
