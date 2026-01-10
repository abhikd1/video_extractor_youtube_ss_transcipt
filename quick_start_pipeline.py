"""
QUICK START - Zero-Loss Video Extraction System
Checks dependencies and runs the complete pipeline
"""

import os
import sys
import subprocess
from pathlib import Path

# Fix Windows console encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass


def check_ffmpeg():
    """Check if FFmpeg is installed"""
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except:
        return False


def check_groq_key():
    """Check if GROQ_API_KEY is set"""
    return os.getenv("GROQ_API_KEY") is not None


def install_dependencies():
    """Install required Python packages"""
    packages = [
        "yt-dlp",
        "youtube-transcript-api",
        "requests",
        "opencv-python",
        "numpy",
        "Pillow"
    ]
    
    print("\n[STEP] Installing required Python packages...")
    for package in packages:
        print(f"  Installing {package}...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", package],
            check=False
        )
    print("[OK] Python packages installed\n")


def check_optional_dependencies():
    """Check for optional dependencies"""
    optional = {}
    
    # try:
    #     import paddleocr
    #     optional['paddleocr'] = True
    # except ImportError:
    #     optional['paddleocr'] = False
    print("[INFO] PaddleOCR check skipped to prevent PDX init conflict")
    optional['paddleocr'] = False # Assume not installed for now
    
    return optional


def print_system_status():
    """Print system status and requirements"""
    print("\n" + "="*70)
    print("ZERO-LOSS VIDEO EXTRACTION SYSTEM - STATUS CHECK")
    print("="*70 + "\n")
    
    # Check FFmpeg
    ffmpeg_ok = check_ffmpeg()
    print(f"[{'OK' if ffmpeg_ok else 'MISSING'}] FFmpeg: {'Installed' if ffmpeg_ok else 'NOT FOUND'}")
    
    # Check Groq API Key
    groq_ok = check_groq_key()
    groq_key = os.getenv("GROQ_API_KEY", "")
    if groq_ok:
        masked_key = groq_key[:10] + "..." + groq_key[-10:] if len(groq_key) > 20 else "***"
        print(f"[OK] Groq API Key: {masked_key}")
    else:
        print(f"[MISSING] Groq API Key: Not set")
    
    # Check optional dependencies
    optional = check_optional_dependencies()
    print(f"[{'OK' if optional['paddleocr'] else 'OPTIONAL'}] PaddleOCR: {'Installed' if optional['paddleocr'] else 'Not installed (OCR will be skipped)'}")
    
    print("\n" + "="*70 + "\n")
    
    return ffmpeg_ok, groq_ok


def print_installation_guide():
    """Print installation instructions for missing dependencies"""
    print("\n" + "="*70)
    print("INSTALLATION REQUIRED")
    print("="*70 + "\n")
    
    if not check_ffmpeg():
        print(">> FFmpeg is REQUIRED but not installed\n")
        print("Install FFmpeg using one of these methods:\n")
        print("Option 1 - Chocolatey (Recommended):")
        print("  choco install ffmpeg\n")
        print("Option 2 - Winget:")
        print("  winget install ffmpeg\n")
        print("Option 3 - Manual:")
        print("  1. Download from: https://www.gyan.dev/ffmpeg/builds/")
        print("  2. Extract to C:\\ffmpeg")
        print("  3. Add C:\\ffmpeg\\bin to System PATH")
        print("  4. Restart PowerShell\n")
    
    if not check_groq_key():
        print(">> Groq API Key is REQUIRED but not set\n")
        print("Set your Groq API key:")
        print("  $env:GROQ_API_KEY=\"your_groq_api_key_here\"\n")
        print("Get a free key at: https://console.groq.com/\n")
    
    print("="*70 + "\n")


def run_pipeline(video_url):
    """Run the complete extraction pipeline"""
    from orchestrator import process_video
    
    print("\n" + "="*70)
    print("STARTING ZERO-LOSS VIDEO EXTRACTION")
    print("="*70)
    print(f"Video URL: {video_url}")
    print("="*70 + "\n")
    
    try:
        result = process_video(video_url)
        
        if result["final_status"] == "success":
            print("\n" + "="*70)
            print("SUCCESS - EXTRACTION COMPLETE")
            print("="*70)
            print(f"\nOutput directory: {result.get('video_id', 'unknown')}")
            print(f"Steps completed: {', '.join(result.get('steps_completed', []))}")
            print(f"Coverage: {'COMPLETE' if result.get('coverage_complete') else 'INCOMPLETE'}")
            if result.get('coverage_confidence'):
                print(f"Confidence: {result['coverage_confidence']:.1%}")
            print("\n" + "="*70 + "\n")
            return True
        else:
            print(f"\n[ERROR] Pipeline failed: {result.get('final_status')}")
            return False
            
    except Exception as e:
        print(f"\n[ERROR] Pipeline failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main entry point"""
    print("""
╔═══════════════════════════════════════════════════════════╗
║   ZERO-LOSS VIDEO EXTRACTION SYSTEM - QUICK START        ║
╚═══════════════════════════════════════════════════════════╝
    """)
    
    # Check system status
    ffmpeg_ok, groq_ok = print_system_status()
    
    # If dependencies missing, show installation guide
    if not ffmpeg_ok or not groq_ok:
        print_installation_guide()
        
        print("After installing missing dependencies:")
        print("  python quick_start_pipeline.py <YOUTUBE_URL>\n")
        sys.exit(1)
    
    # Check if video URL provided
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python quick_start_pipeline.py <YOUTUBE_URL>\n")
        print("Example:")
        print('  python quick_start_pipeline.py "https://youtu.be/38nycSKJhiE"\n')
        sys.exit(1)
    
    video_url = sys.argv[1]
    
    # Ask to install Python dependencies
    print("Installing/updating Python dependencies...")
    install_dependencies()
    
    # Run the pipeline
    success = run_pipeline(video_url)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
