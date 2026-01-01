# 🎯 COMPLETE SETUP GUIDE
## Zero-Loss YouTube Video Extractor

**Total setup time: 5-15 minutes**

---

## ✅ STEP 1: Verify Python Installation (2 minutes)

### Check if Python is installed:
```bash
python --version
```

**Expected output:** `Python 3.8` or higher

### If Python is NOT installed:
1. Download from: https://www.python.org/downloads/
2. **IMPORTANT:** Check "Add Python to PATH" during installation
3. Restart terminal/command prompt
4. Verify: `python --version`

---

## ✅ STEP 2: Install Core Dependencies (3 minutes)

### Navigate to the project folder:
```bash
cd "c:/Users/sumit/fast ai learning/video_extractor"
```

### Install required packages:
```bash
pip install -r requirements.txt
```

**This installs:**
- `youtube-transcript-api` - For transcript extraction
- `yt-dlp` - For video metadata and download
- `paddleocr` - For text extraction from images
- `Pillow` - For image processing

### Verify installation:
```bash
python -c "import youtube_transcript_api; import yt_dlp; print('✅ Core packages installed')"
```

---

## ✅ STEP 3: Install FFmpeg (Optional - 5 minutes)

**Only needed if you want to extract video frames.**

### Windows:
1. Download from: https://www.gyan.dev/ffmpeg/builds/
2. Choose: `ffmpeg-release-essentials.zip`
3. Extract to: `C:\ffmpeg`
4. Add to PATH:
   - Search "Environment Variables" in Windows
   - Edit "Path" under System Variables
   - Add: `C:\ffmpeg\bin`
5. Restart terminal
6. Verify: `ffmpeg -version`

### Mac:
```bash
brew install ffmpeg
```

### Linux:
```bash
sudo apt update
sudo apt install ffmpeg
```

---

## ✅ STEP 4: Test the Installation (2 minutes)

### Quick test with a sample video:
```bash
python quick_start.py
```

**Then:**
1. Choose option `1` (fast extraction)
2. Enter this test URL: `https://www.youtube.com/watch?v=dQw4w9WgXcQ`
3. Wait 10-30 seconds

**Expected output:**
```
✅ Transcript saved: XXX segments
✅ Metadata extracted: [Video Title]
✅ EXTRACTION COMPLETE
```

### Check the output:
```bash
dir extracted_videos
```

You should see a folder with the video ID.

---

## ✅ STEP 5: Verify OCR (Optional - 2 minutes)

**Only needed if you want text extraction from screenshots.**

### Test OCR installation:
```bash
python -c "from paddleocr import PaddleOCR; print('✅ OCR ready')"
```

**If this fails:**
```bash
pip install paddleocr
```

---

## 🎯 YOU'RE READY!

### Quick Start Commands:

#### Extract single video (fast):
```bash
python quick_start.py "https://youtube.com/watch?v=VIDEO_ID"
```

#### Extract multiple videos:
```bash
python extract_all.py "URL1" "URL2" "URL3"
```

#### Interactive mode:
```bash
python quick_start.py
```

---

## 🔧 Troubleshooting

### Issue: "pip is not recognized"
**Solution:**
```bash
python -m pip install -r requirements.txt
```

### Issue: "Permission denied"
**Solution (Windows):**
Run Command Prompt as Administrator

**Solution (Mac/Linux):**
```bash
sudo pip install -r requirements.txt
```

### Issue: "No module named 'youtube_transcript_api'"
**Solution:**
```bash
pip install youtube-transcript-api yt-dlp
```

### Issue: FFmpeg not working
**Solution:**
- Restart terminal after installation
- Verify PATH is set correctly
- Or skip frame extraction (use FAST mode only)

---

## 📊 What Each File Does

| File | Purpose |
|------|---------|
| `extract_all.py` | Core extraction engine |
| `ocr_processor.py` | Text extraction from images |
| `quick_start.py` | User-friendly interface |
| `requirements.txt` | Package dependencies |
| `README.md` | Full documentation |
| `SETUP_GUIDE.md` | This file |

---

## 🚀 Next Steps

1. **Read the README.md** for detailed usage
2. **Try extracting a video** you want to learn from
3. **Check the output** in `extracted_videos/`
4. **Use the transcript** for faster learning

---

## 💡 Pro Tips

- Start with **FAST mode** (no video download)
- Only use **COMPLETE mode** for visual-heavy content
- Batch process videos overnight
- Use extracted transcripts with AI for summaries

---

## ❓ Need Help?

1. Check `README.md` for detailed examples
2. Run `python quick_start.py --help`
3. Review error messages carefully
4. Ensure all dependencies are installed

---

**Setup complete! Happy learning! 🎓**
