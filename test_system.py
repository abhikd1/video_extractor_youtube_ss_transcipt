#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Knowledge Machine v3 - System Test
Quick test to verify all components are working
"""

import sys
import os
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    sys.stdout.reconfigure(encoding='utf-8')


def test_imports():
    """Test if all required modules can be imported"""
    print("🧪 Testing imports...")
    
    try:
        import cv2
        print("  ✅ OpenCV (cv2)")
    except ImportError:
        print("  ❌ OpenCV (cv2) - Install: pip install opencv-python")
        return False
    
    try:
        import numpy as np
        print("  ✅ NumPy")
    except ImportError:
        print("  ❌ NumPy - Install: pip install numpy")
        return False
    
    try:
        from skimage.metrics import structural_similarity
        print("  ✅ scikit-image")
    except ImportError:
        print("  ❌ scikit-image - Install: pip install scikit-image")
        return False
    
    try:
        import pytesseract
        print("  ✅ pytesseract")
    except ImportError:
        print("  ⚠️  pytesseract - Install: pip install pytesseract (optional for OCR)")
    
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        print("  ✅ youtube-transcript-api")
    except ImportError:
        print("  ⚠️  youtube-transcript-api - Install: pip install youtube-transcript-api (optional)")
    
    return True


def test_core_files():
    """Test if core system files exist"""
    print("\n📁 Testing core files...")
    
    required_files = [
        "master_pipeline.py",
        "extract_all.py",
        "smart_frame_selector.py",
        "screenshot_consolidator.py",
        "ocr_processor.py"
    ]
    
    all_exist = True
    for filename in required_files:
        filepath = Path(filename)
        if filepath.exists():
            print(f"  ✅ {filename}")
        else:
            print(f"  ❌ {filename} - MISSING!")
            all_exist = False
    
    return all_exist


def test_system_logic():
    """Test if core modules can be imported"""
    print("\n🔧 Testing system logic...")
    
    try:
        from smart_frame_selector import run_phase1
        print("  ✅ Phase 1 (smart_frame_selector)")
    except Exception as e:
        print(f"  ❌ Phase 1 failed: {e}")
        return False
    
    try:
        from screenshot_consolidator import run_phase2
        print("  ✅ Phase 2 (screenshot_consolidator)")
    except Exception as e:
        print(f"  ❌ Phase 2 failed: {e}")
        return False
    
    try:
        from extract_all import extract_all
        print("  ✅ Infrastructure (extract_all)")
    except Exception as e:
        print(f"  ❌ Infrastructure failed: {e}")
        return False
    
    try:
        from ocr_processor import run_ocr
        print("  ✅ OCR (ocr_processor)")
    except Exception as e:
        print(f"  ❌ OCR failed: {e}")
        return False
    
    return True


def test_external_tools():
    """Test if external tools are available"""
    print("\n🛠️  Testing external tools...")
    
    # Test yt-dlp
    import subprocess
    try:
        result = subprocess.run(
            ["yt-dlp", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print(f"  ✅ yt-dlp (version: {result.stdout.strip()})")
        else:
            print("  ❌ yt-dlp - Not working properly")
    except FileNotFoundError:
        print("  ❌ yt-dlp - Install: pip install yt-dlp")
    except Exception as e:
        print(f"  ⚠️  yt-dlp - Error: {e}")
    
    # Test Tesseract (optional)
    try:
        import pytesseract
        version = pytesseract.get_tesseract_version()
        print(f"  ✅ Tesseract OCR (version: {version})")
    except:
        print("  ⚠️  Tesseract OCR - Not installed (optional for OCR)")


def main():
    """Run all tests"""
    print("=" * 80)
    print("🧠 KNOWLEDGE MACHINE v3 - SYSTEM TEST")
    print("=" * 80)
    
    results = []
    
    # Run tests
    results.append(("Imports", test_imports()))
    results.append(("Core Files", test_core_files()))
    results.append(("System Logic", test_system_logic()))
    test_external_tools()  # Informational only
    
    # Summary
    print("\n" + "=" * 80)
    print("📊 TEST SUMMARY")
    print("=" * 80)
    
    all_passed = True
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
        if not passed:
            all_passed = False
    
    print("=" * 80)
    
    if all_passed:
        print("\n✅ ALL TESTS PASSED - System is ready!")
        print("\nQuick start:")
        print('  python master_pipeline.py --url "https://youtube.com/watch?v=VIDEO_ID"')
        return 0
    else:
        print("\n❌ SOME TESTS FAILED - Please fix the issues above")
        return 1


if __name__ == "__main__":
    sys.exit(main())
