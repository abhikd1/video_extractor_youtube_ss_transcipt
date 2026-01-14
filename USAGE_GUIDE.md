# 🧠 KNOWLEDGE MACHINE v3 - COMPLETE USAGE GUIDE

## 📋 Table of Contents
1. [Quick Start](#quick-start)
2. [Single Video Processing](#single-video-processing)
3. [Batch Processing](#batch-processing)
4. [Understanding the Algorithms](#understanding-the-algorithms)
5. [Tuning & Optimization](#tuning--optimization)
6. [Troubleshooting](#troubleshooting)

---

## 🚀 Quick Start

### Test the System
```bash
python test_system.py
```
This checks if all dependencies are installed.

### Process One Video
```bash
python master_pipeline.py --url "https://youtube.com/watch?v=VIDEO_ID"
```

### Process Multiple Videos (Sequential - Recommended for Low RAM)
```bash
python sequential_batch.py videos.txt --aggressive
```

---

## 📹 Single Video Processing

### Basic Commands

**1. Simple extraction:**
```bash
python master_pipeline.py --url "https://youtube.com/watch?v=VIDEO_ID"
```

**2. With aggressive consolidation (fewer slides):**
```bash
# First, update screenshot_consolidator.py to use aggressive mode
# Or use the comparison tool to test both
python compare_consolidation.py "runs/VIDEO_ID/frames/raw"
```

**3. With OCR:**
```bash
python master_pipeline.py --url "VIDEO_URL" --ocr
```
*Note: Requires Tesseract OCR installed*

**4. With transcript:**
```bash
python master_pipeline.py --url "VIDEO_URL" --transcript
```

**5. Full processing:**
```bash
python master_pipeline.py --url "VIDEO_URL" --ocr --transcript
```

### Output Structure
```
runs/VIDEO_ID/
├── video/
│   └── video.mp4                    # Downloaded video
├── frames/
│   ├── raw/                         # Phase 1: 500-800 frames
│   │   ├── frame_00000_N.png       # _N = normal
│   │   ├── frame_00001_S.png       # _S = scroll detected
│   │   └── ...
│   ├── final/                       # Phase 2: 20-50 slides
│   │   ├── slide_000.png
│   │   ├── slide_001.png
│   │   ├── ...
│   │   └── ocr_text.txt            # (if --ocr used)
│   ├── final_original/              # (if comparison run)
│   └── final_aggressive/            # (if comparison run)
├── transcript.txt                   # (if --transcript used)
├── extraction_report.json           # Processing statistics
└── comparison.html                  # (if comparison generated)
```

---

## 📦 Batch Processing

### For Low-RAM Systems (< 8GB Free) - RECOMMENDED FOR YOU

**Your System:** AMD Ryzen, 14GB RAM (only 2.6GB free)

Use **sequential processing** (one video at a time):

```bash
python sequential_batch.py videos.txt --aggressive
```

**Why Sequential?**
- ✅ Memory-efficient (processes one video at a time)
- ✅ Predictable memory usage
- ✅ Built-in garbage collection
- ✅ Progress tracking
- ❌ Slower than parallel (but safer)

### Create videos.txt

```txt
# Knowledge Machine v3 - Video List
# One URL per line, comments start with #

https://youtube.com/watch?v=VIDEO_ID_1
https://youtube.com/watch?v=VIDEO_ID_2
https://youtube.com/watch?v=VIDEO_ID_3

# Add more videos below:
```

### Batch Processing Options

**1. Basic batch:**
```bash
python sequential_batch.py videos.txt
```

**2. With aggressive consolidation (recommended):**
```bash
python sequential_batch.py videos.txt --aggressive
```

**3. Full processing:**
```bash
python sequential_batch.py videos.txt --aggressive --ocr --transcript
```

**4. Continue on errors:**
```bash
python sequential_batch.py videos.txt --aggressive --continue-on-error
```

### Expected Performance

**Your System (AMD Ryzen, 14GB RAM):**
- Single video (30 min): ~5-8 minutes
- 10 videos: ~50-80 minutes (sequential)
- Memory usage: ~2-4GB per video

---

## 🔍 Understanding the Algorithms

### Phase 1: Paranoid Capture (Zero-Loss)

**File:** `smart_frame_selector.py`

**What it does:**
- Samples video at 5 FPS (~200ms intervals)
- Detects pixel changes > 0.5%
- Waits for 3-frame stability (~0.6s)
- Uses optical flow to detect scrolling
- 3-frame ring buffer for flash recovery

**Output:** 500-800 frames for 30-min video

**Current Logic:**
```python
# Sample rate
SAMPLE_EVERY = max(1, int(fps / 5))  # ~5 FPS

# Activity detection
if change_ratio > 0.005:  # 0.5% pixel change
    capture_potential_frame()

# Stability plateau
if stability_counter >= 3:  # 3 frames stable
    save_frame()

# Scroll detection
if vertical_motion > 1.8:  # Optical flow threshold
    mark_as_scroll()  # Tag with _S
```

---

### Phase 2: Consolidation

#### Original Algorithm (Conservative)

**File:** `screenshot_consolidator.py`

**Settings:**
- SSIM threshold: **0.95** (very strict)
- Ink growth: **3%** required
- Scroll protection: ON

**Logic:**
```python
if SSIM > 0.95:  # 95% similar
    if ink_growth >= 3%:
        replace_old_with_new()  # Progressive build
    else:
        keep_old()  # Too conservative!
else:
    keep_both()  # Different slides
```

**Output:** 20-50 slides (38-50% reduction)

**Problem:** Keeps too many similar slides

---

#### Aggressive Algorithm (Smart)

**File:** `screenshot_consolidator_aggressive.py`

**Settings:**
- SSIM threshold: **0.85** (more lenient)
- Ink growth: **1%** required
- Perceptual hash: ON
- Temporal grouping: 2.0s minimum gap

**Logic:**
```python
# Step 1: Perceptual hash (fast duplicate detection)
if hash_distance <= 8:
    if ink_growth >= 1%:
        replace_old()
    else:
        keep_old()
    continue

# Step 2: SSIM check
if SSIM > 0.85:  # 85% similar (more lenient)
    if scroll_detected:
        keep_both()  # Never merge scrolls
    elif time_gap < 2.0s:
        if ink_growth >= 1%:
            replace_old()
    else:
        keep_both()
else:
    keep_both()  # Different slides
```

**Output:** 10-30 slides (60-70% reduction)

**Benefit:** Removes more redundancy, less manual cleanup

---

## 🎯 Tuning & Optimization

### When to Use Each Mode

| Scenario | Recommended Mode | Why |
|----------|-----------------|-----|
| Lecture slides (static) | **Aggressive** | Removes progressive builds effectively |
| Coding tutorials | **Aggressive** | Keeps only final code states |
| Whiteboard explanations | **Original** | Preserves drawing progression |
| Scrolling documents | **Either** | Scroll protection works in both |
| Fast-paced content | **Original** | More conservative, safer |

### Compare Both Modes

```bash
# Test on existing raw frames
python compare_consolidation.py "runs/VIDEO_ID/frames/raw"

# Generate visual comparison
python generate_comparison_html.py \
    "runs/VIDEO_ID/frames/final_original" \
    "runs/VIDEO_ID/frames/final" \
    "comparison.html"

# Open in browser
start comparison.html
```

### Tuning Constants

**If you need fewer slides (more aggressive):**

Edit `screenshot_consolidator_aggressive.py`:
```python
SSIM_THRESHOLD = 0.80           # Lower = more aggressive (was 0.85)
INK_GROWTH_RATIO = 1.005        # Lower = more aggressive (was 1.01)
MIN_TIME_GAP = 3.0              # Higher = more aggressive (was 2.0)
PERCEPTUAL_HASH_THRESHOLD = 10  # Higher = more aggressive (was 8)
```

**If you need more slides (more conservative):**
```python
SSIM_THRESHOLD = 0.90           # Higher = more conservative
INK_GROWTH_RATIO = 1.02         # Higher = more conservative
MIN_TIME_GAP = 1.0              # Lower = more conservative
PERCEPTUAL_HASH_THRESHOLD = 6   # Lower = more conservative
```

---

## 🐛 Troubleshooting

### Common Issues

**1. "Too many slides in final output (>50)"**

**Solution:**
```bash
# Use aggressive mode
python sequential_batch.py videos.txt --aggressive

# Or tune the constants (see above)
```

**2. "OCR failed: tesseract not installed"**

**Solution:**
```bash
# Install Tesseract OCR
choco install tesseract

# Or skip OCR
python master_pipeline.py --url "VIDEO_URL"  # No --ocr flag
```

**3. "Transcript failed"**

**Solution:**
```bash
# Install/update youtube-transcript-api
pip install --upgrade youtube-transcript-api

# Or skip transcript
python master_pipeline.py --url "VIDEO_URL"  # No --transcript flag
```

**4. "Out of memory / System slow"**

**Solution:**
```bash
# Use sequential batch (not parallel)
python sequential_batch.py videos.txt

# Close other applications
# Process fewer videos at once
```

**5. "Missing important slides"**

**Solution:**
```bash
# Use original (conservative) mode
python master_pipeline.py --url "VIDEO_URL"

# Check raw frames manually
explorer "runs\VIDEO_ID\frames\raw"
```

**6. "Download failed"**

**Solution:**
```bash
# Update yt-dlp
pip install --upgrade yt-dlp

# Try different format
# (edit extract_all.py, change "-f mp4" to "-f best")
```

---

## 📊 Performance Metrics

### Expected Results (30-min video)

| Phase | Time | Output | Memory |
|-------|------|--------|--------|
| Download | 1-2 min | video.mp4 | ~500MB |
| Phase 1 | 3-5 min | 500-800 frames | ~2GB |
| Phase 2 (Original) | 30-60s | 20-50 slides | ~1GB |
| Phase 2 (Aggressive) | 30-60s | 10-30 slides | ~1GB |
| OCR (optional) | 1-2 min | ocr_text.txt | ~500MB |
| **Total** | **5-10 min** | **Complete** | **~4GB peak** |

### Your System Capacity

**AMD Ryzen, 14GB RAM (2.6GB free):**
- ✅ Can process 1 video at a time comfortably
- ⚠️ Parallel processing NOT recommended (memory issues)
- ✅ Sequential batch processing works well
- ✅ Can process 10-20 videos overnight

---

## 🎓 Best Practices

### For Your System (Low RAM)

1. **Always use sequential batch processing**
   ```bash
   python sequential_batch.py videos.txt --aggressive
   ```

2. **Close other applications before processing**
   - Close browser tabs
   - Close heavy applications
   - Free up RAM

3. **Use aggressive mode for most content**
   - Reduces manual cleanup
   - Faster processing
   - Less disk space

4. **Process in smaller batches**
   - 5-10 videos at a time
   - Check results between batches

5. **Monitor memory usage**
   - Task Manager → Performance → Memory
   - If > 90% usage, stop and restart

---

## 📚 File Reference

| File | Purpose | Modify? |
|------|---------|---------|
| `master_pipeline.py` | Single video processing | ✅ Safe |
| `sequential_batch.py` | Batch processing (low RAM) | ✅ Safe |
| `parallel_batch.py` | Parallel processing (high RAM) | ❌ Don't use |
| `smart_frame_selector.py` | Phase 1 capture | ❌ Don't modify |
| `screenshot_consolidator.py` | Phase 2 original | ⚠️ Can tune |
| `screenshot_consolidator_aggressive.py` | Phase 2 aggressive | ⚠️ Can tune |
| `compare_consolidation.py` | Test both modes | ✅ Use often |
| `test_system.py` | System check | ✅ Run first |
| `extract_all.py` | Download logic | ✅ Safe |
| `ocr_processor.py` | OCR logic | ✅ Safe |

---

## ✅ Quick Command Reference

```bash
# Test system
python test_system.py

# Single video
python master_pipeline.py --url "VIDEO_URL"

# Batch processing (recommended for you)
python sequential_batch.py videos.txt --aggressive

# Compare modes
python compare_consolidation.py "runs/VIDEO_ID/frames/raw"

# Generate visual comparison
python generate_comparison_html.py \
    "runs/VIDEO_ID/frames/final_original" \
    "runs/VIDEO_ID/frames/final" \
    "comparison.html"
```

---

**System Status:** ✅ 100% Ready  
**Recommended Mode:** Sequential Batch + Aggressive Consolidation  
**Your System:** Perfect for sequential processing  

**Happy extracting! 🎉**
