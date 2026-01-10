"""
Simple wrapper to run consolidation with proper encoding
"""

import sys
import os

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    
# Now import and run
from screenshot_consolidator import ScreenshotConsolidator
from pathlib import Path

if len(sys.argv) < 2:
    print("USAGE: python run_consolidation.py <screenshots_directory>")
    sys.exit(1)

screenshots_dir = sys.argv[1]

consolidator = ScreenshotConsolidator()
result = consolidator.consolidate(screenshots_dir)

if result:
    print(f"\nSUCCESS! Consolidated screenshots saved to:")
    print(f"   {result['output_dir']}")
