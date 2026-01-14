# ⚡ KNOWLEDGE MACHINE v3 - QUICK REFERENCE

## 🎯 ONE-COMMAND USAGE

```bash
# Basic extraction
python master_pipeline.py --url "https://youtube.com/watch?v=VIDEO_ID"

# With OCR
python master_pipeline.py --url "https://youtube.com/watch?v=VIDEO_ID" --ocr
```

---

## 📁 OUTPUT STRUCTURE

```
runs/VIDEO_ID/
├── video/video.mp4          # Downloaded video
└── frames/
    ├── raw/                 # Phase 1: 500-800 frames
    │   ├── frame_00000_N.png
    │   ├── frame_00001_S.png  (_S = scroll detected)
    │   └── ...
    └── final/               # Phase 2: 20-50 slides
        ├── slide_000.png
        ├── slide_001.png
        ├── ...
        └── ocr_text.txt     # (if --ocr used)
```

---

## 🏗️ TWO-PHASE ARCHITECTURE

### Phase 1: PARANOID CAPTURE
**File:** `smart_frame_selector.py`  
**Goal:** Never miss anything  
**Output:** 500-800 frames  

**Mechanisms:**
- ✅ 5 FPS sampling
- ✅ 0.5% pixel change detection
- ✅ 3-frame stability plateau
- ✅ Optical flow scroll detection
- ✅ Flash recovery buffer

### Phase 2: RUTHLESS CONSOLIDATION
**File:** `screenshot_consolidator.py`  
**Goal:** Remove redundancy, keep meaning  
**Output:** 20-50 slides  

**Mechanisms:**
- ✅ SSIM ≥ 0.95 (structural similarity)
- ✅ 3% ink growth requirement
- ✅ Scroll-aware (never merge `_S` frames)
- ✅ Superset rule (keeps final state)

---

## 🚫 FORBIDDEN ACTIONS

❌ Modify Phase 1 or Phase 2 core logic  
❌ Use OCR for capture decisions  
❌ Lower SSIM below 0.95  
❌ Merge scrolled content  
❌ Guess missing information  

---

## ✅ SAFE EXTENSIONS

✅ Add transcript integration  
✅ Generate study materials  
✅ Create search indexes  
✅ Build knowledge graphs  
✅ Enhance CLI interface  

**Rule:** All extensions must be DOWNSTREAM of Phase 2

---

## 🎯 QUALITY METRICS

| Metric | Expected Value |
|--------|----------------|
| Phase 1 frames | 500-800 (30-min video) |
| Phase 2 slides | 20-50 (30-min video) |
| Reduction rate | 90-95% |
| Processing time | ~5 minutes |
| Information loss | 0% |

---

## 🐛 TROUBLESHOOTING

| Problem | Likely Cause | Solution |
|---------|--------------|----------|
| Too many final slides (>100) | Phase 2 not consolidating | Check SSIM threshold |
| Too few final slides (<10) | Over-consolidation | Check ink growth ratio |
| Missing content | Phase 1 too conservative | Check activity threshold |
| Duplicate slides | Phase 2 not working | Check scroll detection |

---

## 🔧 TUNING CONSTANTS (RARE)

**Phase 1** (`smart_frame_selector.py`):
- `SCROLL_THRESHOLD = 1.8` (1.5-2.5)
- `STABILITY_THRESHOLD = 3` (2-5)
- `ACTIVITY_THRESHOLD = 0.005` (0.003-0.01)

**Phase 2** (`screenshot_consolidator.py`):
- `INK_GROWTH_RATIO = 1.03` (1.02-1.05)
- `SSIM_THRESHOLD = 0.95` (0.90-0.97)

**⚠️ Only change if you have a specific, measured problem**

---

## 📚 KEY FILES

| File | Role | Modify? |
|------|------|---------|
| `master_pipeline.py` | Orchestrator | ✅ Safe |
| `extract_all.py` | Infrastructure | ✅ Safe |
| `smart_frame_selector.py` | Phase 1 | ❌ No |
| `screenshot_consolidator.py` | Phase 2 | ❌ No |
| `ocr_processor.py` | OCR | ✅ Safe |

---

## 🎓 WORKFLOW

1. **Extract:** `python master_pipeline.py --url "VIDEO_URL" --ocr`
2. **Review:** Check `runs/VIDEO_ID/frames/final/`
3. **Use:** Feed slides + OCR text to your RAG/AI system
4. **Study:** Never watch the video again

---

## 🔒 THE GOLDEN RULES

1. **Phase separation is sacred**
2. **If not visible, don't infer**
3. **Paranoid capture, ruthless consolidation**
4. **Protect the core, extend the periphery**
5. **Zero information loss, always**

---

*For complete documentation, see `ULTIMATE_SYSTEM.md`*
