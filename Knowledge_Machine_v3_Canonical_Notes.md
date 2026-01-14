# Knowledge Machine v3
# Canonical Engineering Notes & Master Constitution

### 1. System Identity & Purpose
Knowledge Machine v3 is a deterministic, offline, computer-vision-based knowledge extraction engine. It converts long educational videos into a minimal, information-dense set of visual states that reflect how a disciplined human student would take notes. It is not an AI summarizer, not an OCR-first system, and not a probabilistic tool. Its primary function is to fossilize human explanations into permanent, reviewable memory without hallucination or loss.

### 2. Core Objectives Timeline
1.  **Objective 1: Zero-Loss Capture** — Never miss semantic information (ACHIEVED - via 1% Sensitivity).
2.  **Objective 2: Human-Aligned Deduplication** — Reduce noise while keeping meaning (ACHIEVED - via Hybrid Hashing).
3.  **Objective 3: Semantic Sweet Spot** — No AI/OCR in decision logic (ACHIEVED).
4.  **Objective 4: Adaptive Sensitivity** — Lectures (1 FPS) vs Code (2 FPS) vs Archive (ACHIEVED - via Mode System).
5.  **Objective 5: Offline, Free, Deterministic Operation** (ACHIEVED).
6.  **Objective 6: Time Compression** — Hours to minutes (ACHIEVED).
7.  **Objective 7: Forensic-Grade Evidence** — Raw data preserved as uint8 arrays (ACHIEVED).

### 3. Two-Phase Architecture (Locked)
Phase separation is sacred and irreversible.

**Phase 1: Evidence Capture (Paranoid)**
Implemented in `smart_frame_selector.py`.
*   **Purpose:** Never miss meaning. Capture everything.
*   **Method:** 18% Center Crop -> Grayscale -> .npy (uint8).
*   **Logic:** Save if pixel delta > 1.0% (1 FPS).
*   **Output:** Forensic evidence files, not slides.

**Phase 2: Ruthless Consolidation (Semantic)**
Implemented in `screenshot_consolidator.py`.
*   **Purpose:** Find stability, remove replicas.
*   **Method:** Plateau Detection (0.12) -> Last Frame Commitment.
*   **Deduplication:** Hybrid Hashing (dHash 3 + pHash 5).
*   **Output:** Human-readable PNG slides.

### 4. The Mode System (Invariant)
A single configuration cannot cover all video types. The system uses specific locked modes:
*   **Lecture:** 1 FPS, 1% Change, 0.12 Plateau (Balanced).
*   **Study:** 1 FPS, 0.8% Change, 0.10 Plateau (Sensitive).
*   **Code:** 2 FPS, 0.5% Change, 0.08 Plateau (High Res).
*   **Archive:** 2 FPS, 0.5% Change, 0.06 Plateau (Maximum Retention).

### 5. File Map & Roles
1.  `master_pipeline.py` — Orchestrator; runs the entire pipeline, handles mode resolution.
2.  `extract_all.py` — Infrastructure; downloads video and prepares workspace.
3.  `smart_frame_selector.py` — Phase 1 watcher; paranoid capture logic (saves .npy).
4.  `screenshot_consolidator.py` — Phase 2 editor; semantic deduplication & stabilization.
5.  `ocr_processor.py` — Optional post-process indexer; never used for decisions.
6.  `debug_hashes.py` — Diagnostic tool for hashing thresholds.

### 6. Known Failure Modes (Solved)
1.  **Typing ghosts** → Solved by Plateau Logic (0.12) & Last Frame Commitment.
2.  **Cursor blink corruption** → Solved by 18% Center Masking.
3.  **Video Noise/Compression** → Solved by Hybrid Hashing (pHash).
4.  **Disk Bloat** → Solved by 1 FPS default and .npy format.
5.  **Over-deduplication** → Solved by tuning pHash Thresholds (5 vs 3).

### 7. Explicitly Forbidden Actions
*   OCR or AI inside capture or consolidation.
*   Lowering thresholds below 0.5%.
*   Merging slides based on OCR text match (too risky).
*   Deleting Phase 1 evidence before verification.
*   Using SSIM (too slow).

### 8. System Contract for Downstream AI
Downstream AI may summarize, explain, index, or structure content strictly based on visible slides. If information is not present in the slides, the AI must explicitly state so. Inference beyond visual evidence is forbidden.

### 9. Final Assessment
Knowledge Machine v3.4 (Ultimate) is COMPLETE. The architecture is frozen. The parameters are optimized. The mode system handles variability. Remaining work is solely batch automation and UI wrappers.
