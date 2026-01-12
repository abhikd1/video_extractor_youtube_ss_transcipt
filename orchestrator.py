"""
ZERO-LOSS VIDEO EXTRACTION ORCHESTRATOR
Fully automated pipeline with Groq-powered coverage verification
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, Optional

# Fix Windows console encoding for emoji support
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

from extract_all import VideoExtractor
from coverage_verifier import verify_video_coverage
from temp_buffer_manager import TempBufferManager


class ZeroLossOrchestrator:
    def __init__(self, video_url: str, groq_api_key: Optional[str] = None):
        self.video_url = video_url
        self.groq_api_key = groq_api_key or os.getenv("GROQ_API_KEY")
        
        if not self.groq_api_key:
            print("[WARNING] GROQ_API_KEY not set. Coverage verification will use heuristics only.")
        else:
            os.environ["GROQ_API_KEY"] = self.groq_api_key
        
        self.extractor = VideoExtractor(video_url)
        self.video_id = self.extractor.video_id
        self.video_path = Path("extracted_videos") / self.video_id
        self.video_file = None

    def run_full_pipeline(self) -> Dict:
        """Execute complete zero-loss extraction pipeline"""
        
        print("\n" + "="*70)
        print(">> ZERO-LOSS VIDEO EXTRACTION PIPELINE")
        print("="*70)
        
        results = {
            "video_id": self.video_id,
            "video_url": self.video_url,
            "steps_completed": [],
            "coverage_complete": False,
            "final_status": "unknown"
        }
        
        # STEP 1: Extract transcript + metadata
        print("\n[STEP 1] Extracting transcript and metadata...")
        try:
            self.extractor.extract_all(download_video=True, extract_frames=False)
            results["steps_completed"].append("extract_all")
            print("[OK] Transcript and metadata extracted")
            
            # Find downloaded video file
            for ext in ['.mp4', '.webm', '.mkv']:
                video_file = self.video_path / f"{self.video_id}{ext}"
                if video_file.exists():
                    self.video_file = str(video_file)
                    break
            
            if not self.video_file:
                print("[WARNING] Video file not found, will download if needed")
                
        except Exception as e:
            print(f"[ERROR] Step 1 failed: {e}")
            results["final_status"] = "failed_extraction"
            return results
        
        # STEP 2: Smart frame selection
        print("\n[STEP 2] Running smart frame selector...")
        try:
            from smart_frame_selector import SmartFrameSelector
            
            if not self.video_file:
                print("[WARNING] Downloading video for frame extraction...")
                self.extractor.download_video()
                for ext in ['.mp4', '.webm', '.mkv']:
                    video_file = self.video_path / f"{self.video_id}{ext}"
                    if video_file.exists():
                        self.video_file = str(video_file)
                        break
            
            if not self.video_file:
                # Try to find any video file in the directory
                for video_file in self.video_path.glob("*.mp4"):
                    self.video_file = str(video_file)
                    break
                for video_file in self.video_path.glob("*.webm"):
                    self.video_file = str(video_file)
                    break
            
            if not self.video_file:
                raise FileNotFoundError(f"No video file found in {self.video_path}")
            
            screenshots_dir = self.video_path / "screenshots_smart"
            screenshots_dir.mkdir(parents=True, exist_ok=True)
            
            selector = SmartFrameSelector()
            selector.process_video(self.video_file, str(screenshots_dir))
            results["steps_completed"].append("smart_frame_selector")
            print("[OK] Smart frames extracted")
            
        except Exception as e:
            print(f"[ERROR] Step 2 failed: {e}")
            results["final_status"] = "failed_frame_selection"
            return results
        
        # STEP 3: OCR processing (optional)
        print("\n[STEP 3] Running OCR processor...")
        try:
            from ocr_processor import OCRProcessor
            
            screenshots_dir = self.video_path / "screenshots_smart"
            if not screenshots_dir.exists() or not list(screenshots_dir.glob("*.jpg")):
                print("[WARNING] No screenshots found for OCR processing")
                raise FileNotFoundError("No screenshots available")
            
            ocr = OCRProcessor()
            if ocr.engine is None:
                print("[WARNING] No OCR engine available, skipping OCR")
                raise ImportError("No OCR engine")
            
            output_file = self.video_path / "ocr_results.json"
            ocr.process_directory(str(screenshots_dir), str(output_file))
            results["steps_completed"].append("ocr_processor")
            print("[OK] OCR processing completed")
            
        except Exception as e:
            print(f"[WARNING] OCR processing skipped or failed: {e}")
            print("    (This is optional and won't affect coverage verification)")
        
        # STEP 4: Coverage verification
        print("\n[STEP 4] Verifying visual coverage...")
        try:
            coverage_result = verify_video_coverage(self.video_id)
            results["steps_completed"].append("coverage_verifier")
            results["coverage_complete"] = coverage_result.coverage_complete
            results["coverage_confidence"] = coverage_result.confidence
            results["missing_timestamps"] = coverage_result.missing_timestamps
            
            print(f"[OK] Coverage verification complete")
            print(f"   Coverage: {'COMPLETE' if coverage_result.coverage_complete else 'INCOMPLETE'}")
            print(f"   Confidence: {coverage_result.confidence:.2%}")
            print(f"   Method: {coverage_result.method_used}")
            
            if not coverage_result.coverage_complete:
                print(f"   Missing timestamps: {len(coverage_result.missing_timestamps)}")
            
        except Exception as e:
            print(f"[ERROR] Step 4 failed: {e}")
            results["final_status"] = "failed_coverage_verification"
            return results
        
        # STEP 5: Fill gaps if needed
        if not coverage_result.coverage_complete and coverage_result.missing_timestamps:
            print(f"\n[STEP 5] Filling {len(coverage_result.missing_timestamps)} missing frames...")
            try:
                if not self.video_file:
                    print("[WARNING] Video file needed for gap filling...")
                    results["final_status"] = "failed_no_video_file"
                    return results
                
                buffer_manager = TempBufferManager(self.video_id)
                
                # Extract missing frames directly (no backup needed for small gaps)
                if len(coverage_result.missing_timestamps) <= 10:
                    print("   Using direct extraction (small gap count)...")
                    extracted = buffer_manager.extract_missing_frames(
                        coverage_result.missing_timestamps,
                        self.video_file
                    )
                    print(f"[OK] Extracted {len(extracted)} missing frames")
                else:
                    print("   Creating temporary backup for efficient extraction...")
                    backup_info = buffer_manager.create_backup(self.video_file)
                    print(f"   Backup created: {backup_info['frame_count']} frames, {backup_info['total_size_mb']:.2f} MB")
                    
                    extracted = buffer_manager.extract_missing_frames(
                        coverage_result.missing_timestamps,
                        self.video_file
                    )
                    print(f"[OK] Extracted {len(extracted)} missing frames")
                    
                    cleanup_result = buffer_manager.delete_backup()
                    print(f"[OK] Temporary backup deleted, freed {cleanup_result['space_freed_mb']:.2f} MB")
                
                results["steps_completed"].append("gap_filling")
                results["frames_added"] = len(extracted)
                
            except Exception as e:
                print(f"[ERROR] Step 5 failed: {e}")
                results["final_status"] = "failed_gap_filling"
                return results
        else:
            print("\n[STEP 5] No gaps to fill - coverage complete!")
        
        # STEP 6: Generate complete report (SKIPPED FOR NOW - will add after core works)
        # print("\n[STEP 6] Generating complete report...")
        # try:
        #     from complete_processor import CompleteProcessor
        #     
        #     processor = CompleteProcessor(self.video_id)
        #     processor.process()
        #     results["steps_completed"].append("complete_processor")
        #     print("[OK] Complete report generated")
        #     
        # except Exception as e:
        #     print(f"[ERROR] Step 6 failed: {e}")
        #     results["final_status"] = "failed_report_generation"
        #     return results
        
        # STEP 7: Optional AI summarization (SKIPPED FOR NOW)
        # print("\n[STEP 7] AI summarization (optional)...")
        # try:
        #     from complete_study_workflow import CompleteStudyWorkflow
        #     
        #     workflow = CompleteStudyWorkflow(self.video_id)
        #     workflow.process()
        #     results["steps_completed"].append("ai_summarization")
        #     print("[OK] AI summarization complete")
        #     
        # except Exception as e:
        #     print(f"[WARNING] AI summarization skipped: {e}")
        #     print("    (This is optional)")
        
        # Final status
        results["final_status"] = "success"
        
        print("\n" + "="*70)
        print(">> PIPELINE COMPLETE!")
        print("="*70)
        print(f"Video ID: {self.video_id}")
        print(f"Output directory: {self.video_path}")
        print(f"Steps completed: {len(results['steps_completed'])}")
        print(f"Coverage: {'[COMPLETE]' if results['coverage_complete'] else '[INCOMPLETE]'}")
        print("="*70 + "\n")
        
        # Save pipeline results
        results_file = self.video_path / "pipeline_results.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        return results


def process_video(video_url: str, groq_api_key: Optional[str] = None) -> Dict:
    """Convenience function to process a single video"""
    orchestrator = ZeroLossOrchestrator(video_url, groq_api_key)
    return orchestrator.run_full_pipeline()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("""
╔═══════════════════════════════════════════════════════════╗
║   ZERO-LOSS VIDEO EXTRACTION ORCHESTRATOR                ║
╚═══════════════════════════════════════════════════════════╝

Usage:
    python orchestrator.py <YOUTUBE_URL> [GROQ_API_KEY]

Example:
    python orchestrator.py "https://youtu.be/38nycSKJhiE"
    python orchestrator.py "https://youtu.be/38nycSKJhiE" "gsk_xxx..."

Environment variable (recommended):
    set GROQ_API_KEY=gsk_xxx...
    python orchestrator.py "https://youtu.be/38nycSKJhiE"
        """)
        sys.exit(1)
    
    video_url = sys.argv[1]
    groq_key = sys.argv[2] if len(sys.argv) > 2 else None
    
    results = process_video(video_url, groq_key)
    
    if results["final_status"] == "success":
        sys.exit(0)
    else:
        sys.exit(1)
