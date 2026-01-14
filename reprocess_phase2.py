import sys
from pathlib import Path
from screenshot_consolidator import run_phase2

def main():
    if len(sys.argv) < 2:
        # Default to our current problematic video if no ID provided
        video_id = "G7wyLvwuu8k"
    else:
        video_id = sys.argv[1]
        
    raw_dir = Path("runs") / video_id / "frames" / "raw"
    
    if not raw_dir.exists():
        print(f"Error: Raw directory not found: {raw_dir}")
        return
        
    print(f"Reprocessing Phase 2 for: {video_id}")
    run_phase2(raw_dir)
    print(f"Finished! Check your 'runs/{video_id}/frames/final' folder.")

if __name__ == "__main__":
    main()
