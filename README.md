# 🚀 Zero-Loss YouTube Video Extractor

**Extract 100% of YouTube video content with zero information loss.**

Automatically extracts:
- ✅ Full transcript with timestamps
- ✅ Video metadata (title, description, chapters, etc)
- ✅ Video frames at regular intervals
- ✅ OCR text from all visual content
- ✅ Structured JSON output for AI processing

---

## 📦 Installation

### Step 1: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Install FFmpeg (Optional - for frame extraction)
**Windows:**
1. Download from: https://ffmpeg.org/download.html
2. Extract and add to PATH
3. Verify: `ffmpeg -version`

**Mac:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt install ffmpeg
```

---

## 🎯 Quick Start

### Method 1: Interactive Mode (Easiest)
```bash
python quick_start.py
```
Follow the on-screen prompts.

### Method 2: Command Line (Single Video)
```bash
python quick_start.py "https://youtube.com/watch?v=VIDEO_ID"
```

### Method 3: Batch Processing
```bash
python extract_all.py "URL1" "URL2" "URL3"
```

### Method 4: Using Presets
```bash
# Fast mode (transcript only)
python quick_start.py --preset learning "URL1" "URL2"

# Complete mode (includes frames + OCR)
python quick_start.py --preset tutorial "URL1"
```

---

## 📊 Extraction Modes

### 🏃 FAST MODE (Default)
**Time:** 10-30 seconds per video  
**Extracts:** Transcript + Metadata + Chapters  
**Best for:** Learning, research, note-taking

```python
from extract_all import VideoExtractor

extractor = VideoExtractor("https://youtube.com/watch?v=abc123")
extractor.extract_all(download_video=False, extract_frames=False)
```

### 🎬 COMPLETE MODE
**Time:** 2-10 minutes per video  
**Extracts:** Everything + Video frames + OCR text  
**Best for:** Visual tutorials, diagrams, code screenshots

```python
extractor = VideoExtractor("https://youtube.com/watch?v=abc123")
extractor.extract_all(download_video=True, extract_frames=True)

# Run OCR on extracted frames
from ocr_processor import process_video_screenshots
process_video_screenshots(extractor.video_id)
```

---

## 📁 Output Structure

```
extracted_videos/
└── VIDEO_ID/
    ├── transcript.txt          # Human-readable timestamped transcript
    ├── transcript.json         # Structured transcript data
    ├── metadata.json           # Full video metadata
    ├── chapters.txt            # Chapter timestamps (if available)
    ├── screenshots/            # Extracted video frames
    │   ├── frame_0001.jpg
    │   ├── frame_0002.jpg
    │   └── ...
    ├── ocr_results.json        # OCR data with confidence scores
    ├── ocr_text.txt            # Extracted text from all frames
    ├── extraction_summary.json # Complete extraction summary
    └── README.txt              # Human-readable summary
```

---

## 🔧 Advanced Usage

### Extract Specific Components

```python
from extract_all import VideoExtractor

extractor = VideoExtractor("https://youtube.com/watch?v=abc123")

# Just transcript
extractor.extract_transcript()

# Just metadata
extractor.extract_metadata()

# Download video only
extractor.download_video()

# Extract frames (requires video download first)
extractor.extract_frames(interval_seconds=5)  # Frame every 5 seconds
```

### Custom OCR Processing

```python
from ocr_processor import OCRProcessor

processor = OCRProcessor(engine="paddleocr")  # or "tesseract" or "easyocr"
results = processor.process_directory("path/to/screenshots")
```

### Batch Processing with Custom Settings

```python
from extract_all import process_multiple_videos

urls = [
    "https://youtube.com/watch?v=VIDEO1",
    "https://youtube.com/watch?v=VIDEO2",
]

results = process_multiple_videos(
    urls,
    download_video=True,
    extract_frames=True
)
```

---

## 💡 Use Cases

### 📚 Learning & Research
```bash
# Extract transcripts for quick reading
python quick_start.py --preset learning "URL1" "URL2" "URL3"
```

### 👨‍💻 Coding Tutorials
```bash
# Extract code from screenshots
python quick_start.py --preset tutorial "TUTORIAL_URL"
```

### 📊 Academic Research
```bash
# Get full transcripts with timestamps for citation
python extract_all.py "LECTURE_URL"
```

### 🎓 Exam Preparation
```bash
# Extract all content for comprehensive review
python quick_start.py --preset tutorial "URL1" "URL2"
```

---

## 🔍 OCR Engine Comparison

| Engine | Accuracy | Speed | Installation |
|--------|----------|-------|--------------|
| **PaddleOCR** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | `pip install paddleocr` |
| **Tesseract** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | Binary + `pip install pytesseract` |
| **EasyOCR** | ⭐⭐⭐⭐ | ⭐⭐⭐ | `pip install easyocr` |

**Recommendation:** PaddleOCR for best results.

---
 
 ## ⚡ Performance Tips
 
 1. **Use FAST mode** for most videos (transcript is usually enough)
 2. **Batch process** multiple videos overnight
 3. **Adjust frame interval** based on video type:
    - Talking head: 30 seconds
    - Tutorial: 10 seconds
    - Fast-paced: 5 seconds
 4. **Skip OCR** if video has no important visual text
 
 ---
 
 ## 🧠 Engineer's Choice: Sensitivity Profiles (Consolidation)
 
 For Phase 2 consolidation (`screenshot_consolidator.py`), use the following sensitivity profiles to balance speed, reduction, and accuracy:
 
 | Video Type | SSIM Threshold | OCR Required? | Purpose |
 | :--- | :--- | :--- | :--- |
 | **Short/Fast Summary (<5m)** | **0.95 - 0.98** | No | High-precision capture of rapid visual changes. |
 | **Long Lecture (1h+)** | **0.85 (Recommended)** | No | Aggressive deduplication for a concise set of 20-30 slides. |
 | **Coding / Exam Prep** | **0.90** | **YES** | Uses "Smart Heuristics" (Code Complete/Sentence Endings) for max logic. |
 
 ### 🔄 The Hybrid Approach
 Our system uses a **Hybrid Visual-Heuristic logic**:
 1. **Visual Clustering (Aggressive):** Rapidly groups similar frames to kill duplicates.
 2. **Smart Selection (Heuristic):** Scans clusters using OCR to find the "Final State" (Code finished, sentence completed).
 
 > **Note:** This approach prioritizes **Zero Loss**. It may result in slightly more slides (~30-60) to ensure every micro-change is captured. For absolute minimal slide counts, manual pruning of the `_consolidated` folder is recommended.
 
 ---
 
 ## 🐛 Troubleshooting
 
 ### "No transcript available"
 - Video has no captions/subtitles
 - Try using Whisper AI for audio transcription
 - Check if video is private/restricted
 
 ### "FFmpeg not found"
 - Install FFmpeg (see installation section)
 - Or use FAST mode (no video download needed)
 
 ### "OCR engine not found"
 - Install at least one OCR engine: `pip install paddleocr`
 - Or skip OCR if not needed
 
 ### "Download failed"
 - Check internet connection
 - Video might be region-restricted
 - Try updating yt-dlp: `pip install -U yt-dlp`
 
 ---

## 📖 Example Workflow

```bash
# 1. Extract transcripts from 10 videos (fast)
python extract_all.py "URL1" "URL2" ... "URL10"

# 2. Review transcripts in extracted_videos/*/transcript.txt

# 3. For videos with important visuals, extract frames
python quick_start.py
> Choose option 2 (complete extraction)
> Enter URL

# 4. Review OCR results in extracted_videos/*/ocr_text.txt

# 5. Use extracted data for:
#    - AI summarization
#    - Note-taking
#    - Exam prep
#    - Research citations
```

---

## 🎯 Next Steps

After extraction, you can:

1. **Feed to AI** for summarization
   ```python
   # Load transcript
   with open('extracted_videos/VIDEO_ID/transcript.txt') as f:
       transcript = f.read()
   
   # Send to Claude/GPT for processing
   ```

2. **Create study notes** from structured JSON
3. **Search across multiple videos** using transcript text
4. **Build a knowledge base** from video content

---

## 📄 License

MIT License - Free to use and modify

---

## 🤝 Contributing

Found a bug? Have a feature request? Open an issue!

---

## ⚠️ Disclaimer

This tool is for personal educational use only. Respect YouTube's Terms of Service and content creators' rights. Do not redistribute extracted content without permission.

---

**Built for maximum learning efficiency. Zero information loss. 100% local processing.**
