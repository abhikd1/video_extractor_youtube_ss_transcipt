"""
QUICK START - ONE-CLICK VIDEO EXTRACTION
Simple interface for the zero-loss extraction system
"""

from extract_all import VideoExtractor, process_multiple_videos
from ocr_processor import process_video_screenshots
from pathlib import Path
import json


def quick_extract_single(url, include_frames=False):
    """
    Extract everything from a single video
    
    Args:
        url: YouTube video URL
        include_frames: If True, downloads video and extracts frames (slower)
    """
    print(f"\n🚀 QUICK EXTRACTION MODE")
    print(f"URL: {url}")
    print(f"Frames: {'Yes' if include_frames else 'No (transcript + metadata only)'}\n")
    
    extractor = VideoExtractor(url)
    result = extractor.extract_all(
        download_video=include_frames,
        extract_frames=include_frames
    )
    
    # If frames were extracted, run OCR
    if include_frames:
        print("\n🔍 Running OCR on extracted frames...")
        process_video_screenshots(extractor.video_id)
    
    return result


def quick_extract_batch(urls, include_frames=False):
    """
    Extract everything from multiple videos
    
    Args:
        urls: List of YouTube video URLs
        include_frames: If True, downloads videos and extracts frames (much slower)
    """
    print(f"\n🚀 BATCH EXTRACTION MODE")
    print(f"Videos: {len(urls)}")
    print(f"Frames: {'Yes' if include_frames else 'No (transcript + metadata only)'}\n")
    
    results = process_multiple_videos(urls, download_video=include_frames, extract_frames=include_frames)
    
    # If frames were extracted, run OCR on all
    if include_frames:
        print("\n🔍 Running OCR on all extracted frames...")
        for result in results:
            if 'video_id' in result:
                process_video_screenshots(result['video_id'])
    
    return results


def interactive_mode():
    """Interactive CLI for video extraction"""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║         ZERO-LOSS VIDEO EXTRACTOR - QUICK START          ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    print("\nWhat would you like to do?")
    print("1. Extract single video (fast - transcript + metadata only)")
    print("2. Extract single video (complete - includes frames + OCR)")
    print("3. Extract multiple videos (fast)")
    print("4. Extract multiple videos (complete)")
    print("5. Run OCR on existing screenshots")
    print("6. View extraction guide")
    
    choice = input("\nEnter choice (1-6): ").strip()
    
    if choice == "1":
        url = input("\nEnter YouTube URL: ").strip()
        quick_extract_single(url, include_frames=False)
    
    elif choice == "2":
        url = input("\nEnter YouTube URL: ").strip()
        print("\n⚠️  This will download the video and extract frames (may take several minutes)")
        confirm = input("Continue? (y/n): ").strip().lower()
        if confirm == 'y':
            quick_extract_single(url, include_frames=True)
    
    elif choice == "3":
        print("\nEnter YouTube URLs (one per line, empty line to finish):")
        urls = []
        while True:
            url = input().strip()
            if not url:
                break
            urls.append(url)
        
        if urls:
            quick_extract_batch(urls, include_frames=False)
    
    elif choice == "4":
        print("\nEnter YouTube URLs (one per line, empty line to finish):")
        urls = []
        while True:
            url = input().strip()
            if not url:
                break
            urls.append(url)
        
        if urls:
            print("\n⚠️  This will download videos and extract frames (may take a long time)")
            confirm = input("Continue? (y/n): ").strip().lower()
            if confirm == 'y':
                quick_extract_batch(urls, include_frames=True)
    
    elif choice == "5":
        video_id = input("\nEnter video ID or directory name: ").strip()
        process_video_screenshots(video_id)
    
    elif choice == "6":
        show_guide()
    
    else:
        print("❌ Invalid choice")


def show_guide():
    """Display quick usage guide"""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                    USAGE GUIDE                            ║
    ╚═══════════════════════════════════════════════════════════╝
    
    📋 EXTRACTION MODES:
    
    1️⃣  FAST MODE (Recommended for most cases)
       - Extracts: Transcript + Metadata + Chapters
       - Time: ~10-30 seconds per video
       - No download required
       - Perfect for: Learning, research, note-taking
    
    2️⃣  COMPLETE MODE (For visual-heavy content)
       - Extracts: Everything + Video frames + OCR text
       - Time: 2-10 minutes per video (depends on length)
       - Downloads video temporarily
       - Perfect for: Tutorials, diagrams, code screenshots
    
    📁 OUTPUT STRUCTURE:
    
    extracted_videos/
    └── VIDEO_ID/
        ├── transcript.txt          (timestamped text)
        ├── transcript.json         (structured data)
        ├── metadata.json           (title, description, etc)
        ├── chapters.txt            (if available)
        ├── screenshots/            (if complete mode)
        │   ├── frame_0001.jpg
        │   └── frame_0002.jpg
        ├── ocr_results.json        (if complete mode)
        ├── ocr_text.txt            (if complete mode)
        └── README.txt              (summary)
    
    💡 TIPS:
    
    - Start with FAST mode to get transcripts quickly
    - Use COMPLETE mode only for visual-heavy content
    - Transcripts include timestamps for easy navigation
    - All data is saved locally for offline access
    
    🔧 REQUIREMENTS:
    
    For FAST mode:
      pip install youtube-transcript-api yt-dlp
    
    For COMPLETE mode (additional):
      pip install paddleocr
      Install FFmpeg: https://ffmpeg.org/download.html
    
    📖 EXAMPLES:
    
    # Single video (fast)
    python quick_start.py
    > Choose option 1
    > Enter URL
    
    # Batch processing
    python quick_start.py
    > Choose option 3
    > Paste URLs (one per line)
    
    # Command line
    python extract_all.py "https://youtube.com/watch?v=abc123"
    
    ═══════════════════════════════════════════════════════════
    """)


# Preset configurations for common use cases
PRESETS = {
    "learning": {
        "description": "Fast extraction for learning/research",
        "download_video": False,
        "extract_frames": False
    },
    "tutorial": {
        "description": "Complete extraction for visual tutorials",
        "download_video": True,
        "extract_frames": True
    },
    "research": {
        "description": "Transcript + metadata for academic research",
        "download_video": False,
        "extract_frames": False
    }
}


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Command line mode
        if sys.argv[1] == "--help":
            show_guide()
        elif sys.argv[1] == "--preset":
            preset = sys.argv[2] if len(sys.argv) > 2 else "learning"
            urls = sys.argv[3:]
            
            if preset in PRESETS:
                config = PRESETS[preset]
                print(f"Using preset: {preset} - {config['description']}")
                process_multiple_videos(
                    urls,
                    download_video=config['download_video'],
                    extract_frames=config['extract_frames']
                )
            else:
                print(f"❌ Unknown preset: {preset}")
                print(f"Available presets: {', '.join(PRESETS.keys())}")
        else:
            # Direct URL processing (fast mode)
            urls = sys.argv[1:]
            quick_extract_batch(urls, include_frames=False)
    else:
        # Interactive mode
        interactive_mode()
