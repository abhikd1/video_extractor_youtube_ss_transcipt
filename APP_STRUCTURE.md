# 🚀 Zero-Loss Video Extractor - App Structure & Architecture

This application is designed to extract **100% of the information** from YouTube videos with zero loss, combining high-fidelity transcripts with intelligent visual extraction and autonomous AI workflows.

---

## 🏗️ Core Architecture

The system is built on a modular pipeline where data flows from raw YouTube URLs to multi-format knowledge blocks.

### 1. Extraction Layer (The Foundation)
*   **`extract_all.py`**: The "Heart" of the system. It handles the heavy lifting of communicating with YouTube to pull transcripts, metadata (title, views, tags), and chapters.
*   **`quick_start.py`**: A user-friendly entry point. It provides a CLI menu to choose between "Fast" (transcript only) and "Complete" (transcript + frames) modes.

### 2. Vision Layer (The Eyes)
*   **`smart_frame_selector.py`**: Instead of just taking a screenshot every 10 seconds, this script uses **Activity Detection**. It monitors pixel changes and captures frames when the screen is "stable" after a change (e.g., when a teacher finishes writing a code block).
*   **`ocr_processor.py`**: Processes the captured frames using PaddleOCR (or Tesseract/EasyOCR) to turn visual images back into searchable text.

### 3. Unified Pipeline
*   **`complete_processor.py`**: The "Orchestrator". It links the Extraction and Vision layers. It downloads the video, runs the smart selector, performs OCR, and generates a **Complete Analysis Report** (`complete_report.md`).

### 4. Translation & Localization
*   **`translate_sync.py`**: A specialized utility that translates Hindi transcripts to English while strictly preserving the `[00:00:00]` timestamp structure.
*   **`translate_ai.py` / `translate_turbo.py`**: Variations of translation engines that use different strategies (Google Translate vs. AI models) for speed and accuracy.

### 5. Autonomous Study Workflow
*   **`complete_study_workflow.py`**: A high-level automation script that uses a browser (Playwright) to send transcripts to **DeepSeek** and **ChatGPT**, then cross-verifies them with a **RAG (Retrieval-Augmented Generation)** system to create a master study document.
*   **`prepare_for_rag.py`**: Formats all extracted data into a single `KNOWLEDGE_BLOCK.json` that can be fed into any LLM or RAG application.

---

## 🔄 How the Files Correlate

```mermaid
graph TD
    URL[YouTube URL] --> |quick_start.py| E[extract_all.py]
    E --> |Metadata| M[metadata.json]
    E --> |Transcript| T[transcript.txt]
    
    E --> |Video Download| V[video.mp4]
    V --> |smart_frame_selector.py| S[Smart Frames]
    S --> |ocr_processor.py| OCR[ocr_text.txt]
    
    T --> |translate_sync.py| TE[English Transcript]
    
    TE & M & OCR --> |complete_processor.py| CR[complete_report.md]
    CR --> |prepare_for_rag.py| KB[KNOWLEDGE_BLOCK.json]
    
    KB --> |complete_study_workflow.py| STUDY[FINAL_STUDY_MATERIAL.md]
```

---

## 📁 Key File Summary

| File | Purpose | Correlation |
| :--- | :--- | :--- |
| **`extract_all.py`** | Raw data extraction | Feeds all other modules with base text/video. |
| **`smart_frame_selector.py`**| Motion-based frame capture | Reduces 1000s of frames to ~20 key "knowledge" frames. |
| **`ocr_processor.py`** | Image-to-Text | Converts visual "slides" into searchable text. |
| **`complete_processor.py`** | Full Pipeline Execution | The main script for a "Zero-Loss" result. |
| **`translate_sync.py`** | Timestamp-preserved translation| Essential for non-English educational videos. |
| **`prepare_for_rag.py`** | AI Data Formatting | Bridges the gap between raw data and AI chat. |
| **`complete_study_workflow.py`**| Autonomous Agent | Final stage: creates the actual study notes. |

---

## 🎯 What this App Can Do
1.  **Watch once, read forever**: Converts any video into a searchable, structured document.
2.  **No more re-watching**: Extract code from screens, diagrams from slides, and every single spoken word.
3.  **AI Ingestion**: Creates "Knowledge Blocks" that make you an expert on the video content instantly when used with AI.
4.  **Multi-Language Mastery**: Seamlessly converts Hindi classes into perfect English study notes.
