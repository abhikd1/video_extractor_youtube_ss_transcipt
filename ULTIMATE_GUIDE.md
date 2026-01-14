# 🧠 Knowledge Machine v3: The Ultimate Extraction Suite

This is the **Ultimate 100% Zero-Loss** version of the Video Extractor. It is designed to capture every significant visual state from a video, de-clutter it using semantic intelligence, and provide an interactive interface for a human "Final Audit."

---

### **🚀 Core Objective** 
Capture **100% of information** (Zero Loss) while maintaining low noise, ensuring the results are ready for RAG (Retrieval Augmented Generation) or deep study.

---

### **🎛️ Operational Modes (28 Specialized Behaviors)**

| Generation | Mode Name | Logical Complexity | Best Use Case |
| :--- | :--- | :--- | :--- |
| **G5 (Latest)** | `exam_golden_midway` | 60% Growth + Continuity Latching | **Cleanest possible notes**; zero clutter. |
| **G5 (Latest)** | `exam_latching` | Phase 2 Latching + Intermediate Ignore | Handwritten board work (shows only final text). |
| **G5 (Latest)** | `exam_human_plus` | Ink-Density Peaks + Human-Blind | High activity lectures with people blocking the board. |
| **G5 (Latest)** | `exam_human` | Global Sweep + Golden Frame Search | Finding the cleanest version of a slide from anywhere in video. |
| **G5 (Latest)** | `exam_pro` | Double-Latching (Stability 2.0) | **Standard Professional Lectures** (150 slides). |
| **G4** | `exam_bulletproof` | 0.3% Sensitivity + 3 FPS | High-stakes exams where every comma matters. |
| **G4** | `exam_final` | Global Memory Cache | Removing long-distance slide repeats (re-flips). |
| **G4** | `exam_stable` | 2s Stability Plateau | Static slide decks (PPT/PDF). |
| **G3** | `ultimate_scroll` | No-Plateau + pHash 20 | **Scrolling PDFs or Code Files**. |
| **G3** | `mcq` | Paranoid + Continuous | Multiple Choice Question videos. |
| **G2** | `code` | 0.5% Sensitivity + 2 FPS | IDEs, Terminals, and Programming tutorials. |
| **G1** | `lecture` | 1.0% Sensitivity | Default starting point for most videos. |

---

### **🛠️ End-to-End Workflow Commands**

#### **Step 1: The "Halt-on-Prune" Run**
Process the video up to the consolidation stage without the costly OCR pass.
```powershell
python master_pipeline.py --url "YOUR_URL" --mode exam_golden_midway --transcript
```

#### **Step 2: Interactive Pruning (Human Audit)**
Once Step 1 finishes, launch the Web UI to filter the final slides in seconds.
```powershell
# Path will be printed at end of Step 1 (usually runs/VIDEO_ID/frames/final)
python ultra_pruner.py "path/to/final/frames"
```
*   **[A]**: Select All
*   **[N]**: Select None
*   **Click**: Pick specific slides.
*   **Keep Selected**: Safely moves your curated set to `final_clean`.

#### **Step 3: Final Clean Results**
Your perfect, human-audited study set is now waiting in:
📂 `runs/VIDEO_ID/frames/final_clean`

---

### **🛡️ Technical Verdict**
This version transforms raw video into a queryable knowledge base by prioritizing **Information Evolution** over raw video frames. 🎯🎓🛡️
