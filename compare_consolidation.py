#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Compare Original vs Aggressive Consolidation
Test both algorithms side-by-side
"""

import sys
import os
from pathlib import Path

if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    sys.stdout.reconfigure(encoding='utf-8')

from screenshot_consolidator import run_phase2 as run_phase2_original
from screenshot_consolidator_aggressive import run_phase2_aggressive


def compare_consolidation(raw_dir: str):
    """Compare original vs aggressive consolidation"""
    raw_path = Path(raw_dir)
    
    if not raw_path.exists():
        print(f"❌ Directory not found: {raw_dir}")
        return
    
    raw_files = list(raw_path.glob("*.png"))
    if not raw_files:
        print(f"❌ No PNG files found in: {raw_dir}")
        return
    
    print("=" * 80)
    print("📊 CONSOLIDATION COMPARISON")
    print("=" * 80)
    print(f"📁 Input: {raw_dir}")
    print(f"📸 Raw frames: {len(raw_files)}")
    print("=" * 80)
    
    # Test Original
    print("\n🔵 ORIGINAL ALGORITHM (Conservative)")
    print("-" * 80)
    print("Settings:")
    print("  • SSIM threshold: 0.95 (very strict)")
    print("  • Ink growth: 3% required")
    print("  • Scroll protection: ON")
    print("-" * 80)
    
    final_original = run_phase2_original(raw_path)
    original_count = len(list(Path(final_original).glob("*.png")))
    original_reduction = ((len(raw_files) - original_count) / len(raw_files)) * 100
    
    print(f"✅ Result: {original_count} slides ({original_reduction:.1f}% reduction)")
    
    # Rename original output
    original_backup = raw_path.parent / "final_original"
    if Path(final_original).exists():
        if original_backup.exists():
            import shutil
            shutil.rmtree(original_backup)
        Path(final_original).rename(original_backup)
    
    # Test Aggressive
    print("\n🔴 AGGRESSIVE ALGORITHM (Smart)")
    print("-" * 80)
    print("Settings:")
    print("  • SSIM threshold: 0.85 (more lenient)")
    print("  • Ink growth: 1% required")
    print("  • Perceptual hash: ON")
    print("  • Temporal grouping: 2.0s minimum gap")
    print("-" * 80)
    
    final_aggressive = run_phase2_aggressive(raw_path)
    aggressive_count = len(list(Path(final_aggressive).glob("*.png")))
    aggressive_reduction = ((len(raw_files) - aggressive_count) / len(raw_files)) * 100
    
    print(f"✅ Result: {aggressive_count} slides ({aggressive_reduction:.1f}% reduction)")
    
    # Summary
    print("\n" + "=" * 80)
    print("📊 COMPARISON SUMMARY")
    print("=" * 80)
    print(f"Raw frames:          {len(raw_files)}")
    print(f"Original algorithm:  {original_count} slides ({original_reduction:.1f}% reduction)")
    print(f"Aggressive algorithm: {aggressive_count} slides ({aggressive_reduction:.1f}% reduction)")
    print(f"Difference:          {original_count - aggressive_count} fewer slides with aggressive")
    print("=" * 80)
    
    print("\n📁 Output directories:")
    print(f"  Original:   {original_backup}")
    print(f"  Aggressive: {final_aggressive}")
    
    print("\n💡 Recommendation:")
    if aggressive_count < original_count * 0.7:
        print("  ⚠️  Aggressive mode removes a LOT - review slides carefully")
    elif aggressive_count < original_count * 0.9:
        print("  ✅ Aggressive mode looks good - significant reduction")
    else:
        print("  ℹ️  Both modes similar - original is fine")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python compare_consolidation.py <raw_frames_directory>")
        print("\nExample:")
        print("  python compare_consolidation.py runs/ZhowkUlvcwI/frames/raw")
        sys.exit(1)
    
    compare_consolidation(sys.argv[1])
