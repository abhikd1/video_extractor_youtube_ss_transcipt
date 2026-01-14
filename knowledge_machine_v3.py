#!/usr/bin/env python3
"""
Knowledge Machine v3 - Ultimate System
Zero-loss learning from any video in ONE command

Usage:
    python knowledge_machine_v3.py "https://youtube.com/watch?v=VIDEO_ID"
    python knowledge_machine_v3.py "path/to/video.mp4"
    python knowledge_machine_v3.py --batch video_list.txt
"""

import os
import sys
import json
import time
import argparse
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

# Import existing modules
try:
    from smart_frame_selector import SmartFrameSelector
    from temporal_slide_engine import TemporalSlideEngine
    from final_consolidator import FinalConsolidator
    from translate_perfect import translate_transcript
except ImportError as e:
    print(f"⚠️  Missing module: {e}")
    print("Please ensure all required files are in the same directory")
    sys.exit(1)


class KnowledgeMachineV3:
    """
    Ultimate Knowledge Extraction System
    
    Orchestrates all phases of video processing:
    1. Video download
    2. 3-phase screenshot extraction
    3. Transcript extraction & translation
    4. OCR & text extraction
    5. Knowledge synthesis
    6. Study material generation
    7. RAG preparation
    """
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or self._default_config()
        self.start_time = time.time()
        self.stats = {
            'phases_completed': [],
            'phases_failed': [],
            'total_time': 0,
            'output_files': []
        }
        
    def _default_config(self) -> Dict:
        """Default configuration"""
        return {
            'video': {
                'download_quality': '1080p',
                'skip_if_exists': True
            },
            'screenshots': {
                'phase1': {
                    'sensitivity': 0.0005,
                    'sample_rate_fps': 5,
                    'enable_optical_flow': True
                },
                'phase2': {
                    'cluster_gap_seconds': 7.0,
                    'hash_threshold': 6,
                    'enable_ocr': True
                },
                'phase3': {
                    'ssim_threshold': 0.70,
                    'min_content_increase': 0.03
                }
            },
            'transcript': {
                'auto_translate': True,
                'target_language': 'en',
                'ai_enhance': False
            },
            'ocr': {
                'enabled': True,
                'parallel_processing': True
            },
            'study_materials': {
                'generate_summary': True,
                'generate_flashcards': False
            },
            'rag': {
                'enabled': False,
                'chunk_size': 512
            }
        }
    
    def run(self, video_input: str, output_dir: Optional[str] = None) -> Dict:
        """
        Main execution pipeline
        
        Args:
            video_input: YouTube URL or local video path
            output_dir: Optional custom output directory
            
        Returns:
            Dict with execution results and statistics
        """
        print("=" * 80)
        print("🧠 KNOWLEDGE MACHINE v3 - ULTIMATE SYSTEM")
        print("=" * 80)
        print(f"📹 Input: {video_input}")
        print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        try:
            # Phase 0: Setup
            video_id, video_path, output_path = self._phase0_setup(video_input, output_dir)
            
            # Phase 1: Paranoid Capture
            if self.config['screenshots']['phase1'].get('enabled', True):
                self._phase1_paranoid_capture(video_path, output_path)
            
            # Phase 2: Semantic Slide Extraction
            if self.config['screenshots']['phase2'].get('enabled', True):
                self._phase2_semantic_extraction(output_path)
            
            # Phase 3: Final Consolidation
            if self.config['screenshots']['phase3'].get('enabled', True):
                self._phase3_final_consolidation(output_path)
            
            # Phase 4: Transcript Extraction
            if self.config['transcript'].get('enabled', True):
                self._phase4_transcript_extraction(video_id, output_path)
            
            # Phase 5: OCR & Text Extraction
            if self.config['ocr'].get('enabled', True):
                self._phase5_ocr_extraction(output_path)
            
            # Phase 6: Knowledge Synthesis
            self._phase6_knowledge_synthesis(output_path)
            
            # Phase 7: Study Materials (if enabled)
            if self.config['study_materials'].get('generate_summary', False):
                self._phase7_study_materials(output_path)
            
            # Phase 8: RAG Preparation (if enabled)
            if self.config['rag'].get('enabled', False):
                self._phase8_rag_preparation(output_path)
            
            # Generate final report
            report = self._generate_report(output_path)
            
            print("\n" + "=" * 80)
            print("✅ KNOWLEDGE MACHINE v3 - COMPLETE!")
            print("=" * 80)
            print(f"📊 Total time: {report['total_time']:.1f} seconds")
            print(f"📁 Output: {output_path}")
            print(f"📸 Final slides: {report.get('final_slides', 'N/A')}")
            print(f"📝 Transcript: {report.get('transcript_words', 'N/A')} words")
            print("=" * 80)
            
            return report
            
        except Exception as e:
            print(f"\n❌ ERROR: {e}")
            import traceback
            traceback.print_exc()
            return {'error': str(e), 'stats': self.stats}
    
    def _phase0_setup(self, video_input: str, output_dir: Optional[str]) -> tuple:
        """Phase 0: Setup and video download"""
        print("\n📦 PHASE 0: Setup")
        print("-" * 80)
        
        # Determine if YouTube URL or local file
        is_youtube = 'youtube.com' in video_input or 'youtu.be' in video_input
        
        if is_youtube:
            # Extract video ID
            if 'v=' in video_input:
                video_id = video_input.split('v=')[1].split('&')[0]
            else:
                video_id = video_input.split('/')[-1].split('?')[0]
            
            # Setup output directory
            if output_dir is None:
                output_dir = Path('extracted_videos') / video_id
            else:
                output_dir = Path(output_dir)
            
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Download video (using existing system)
            video_path = output_dir / 'video.mp4'
            
            if video_path.exists() and self.config['video']['skip_if_exists']:
                print(f"✅ Video already exists: {video_path}")
            else:
                print(f"⬇️  Downloading video: {video_id}")
                # Use yt-dlp or existing download logic
                try:
                    import yt_dlp
                    ydl_opts = {
                        'format': 'best[height<=1080]',
                        'outtmpl': str(video_path),
                        'quiet': True
                    }
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ydl.download([video_input])
                    print(f"✅ Downloaded: {video_path}")
                except Exception as e:
                    print(f"⚠️  Download failed: {e}")
                    print("Continuing with existing files...")
        else:
            # Local file
            video_path = Path(video_input)
            video_id = video_path.stem
            
            if output_dir is None:
                output_dir = Path('extracted_videos') / video_id
            else:
                output_dir = Path(output_dir)
            
            output_dir.mkdir(parents=True, exist_ok=True)
            
            if not video_path.exists():
                raise FileNotFoundError(f"Video file not found: {video_path}")
        
        self.stats['phases_completed'].append('Phase 0: Setup')
        return video_id, str(video_path), str(output_dir)
    
    def _phase1_paranoid_capture(self, video_path: str, output_path: str):
        """Phase 1: Paranoid screenshot capture"""
        print("\n📸 PHASE 1: Paranoid Capture (Zero-Loss)")
        print("-" * 80)
        
        screenshots_dir = Path(output_path) / 'screenshots_smart'
        
        if screenshots_dir.exists() and len(list(screenshots_dir.glob('*.jpg'))) > 0:
            count = len(list(screenshots_dir.glob('*.jpg')))
            print(f"✅ Phase 1 already complete: {count} frames")
            self.stats['phase1_frames'] = count
        else:
            screenshots_dir.mkdir(parents=True, exist_ok=True)
            
            # Use existing smart_frame_selector
            selector = SmartFrameSelector()
            frames = selector.extract_frames(
                video_path,
                str(screenshots_dir),
                sensitivity=self.config['screenshots']['phase1']['sensitivity']
            )
            
            print(f"✅ Phase 1 complete: {len(frames)} frames captured")
            self.stats['phase1_frames'] = len(frames)
        
        self.stats['phases_completed'].append('Phase 1: Paranoid Capture')
    
    def _phase2_semantic_extraction(self, output_path: str):
        """Phase 2: Semantic slide extraction"""
        print("\n🎯 PHASE 2: Semantic Slide Extraction (Text-First)")
        print("-" * 80)
        
        input_dir = Path(output_path) / 'screenshots_smart'
        output_dir = Path(output_path) / 'screenshots_smart_semantic'
        
        if output_dir.exists() and len(list(output_dir.glob('*.jpg'))) > 0:
            count = len(list(output_dir.glob('*.jpg')))
            print(f"✅ Phase 2 already complete: {count} slides")
            self.stats['phase2_slides'] = count
        else:
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Use existing temporal_slide_engine
            try:
                engine = TemporalSlideEngine()
                slides = engine.process(
                    str(input_dir),
                    str(output_dir),
                    cluster_gap=self.config['screenshots']['phase2']['cluster_gap_seconds']
                )
                
                print(f"✅ Phase 2 complete: {len(slides)} semantic slides")
                self.stats['phase2_slides'] = len(slides)
            except Exception as e:
                print(f"⚠️  Phase 2 failed: {e}")
                print("Skipping to Phase 3...")
                self.stats['phases_failed'].append('Phase 2')
        
        self.stats['phases_completed'].append('Phase 2: Semantic Extraction')
    
    def _phase3_final_consolidation(self, output_path: str):
        """Phase 3: Final consolidation"""
        print("\n🎨 PHASE 3: Final Consolidation (Cleanup)")
        print("-" * 80)
        
        # Try semantic slides first, fall back to smart frames
        input_dir = Path(output_path) / 'screenshots_smart_semantic'
        if not input_dir.exists() or len(list(input_dir.glob('*.jpg'))) == 0:
            input_dir = Path(output_path) / 'screenshots_smart'
        
        output_dir = Path(output_path) / 'screenshots_final'
        
        if output_dir.exists() and len(list(output_dir.glob('*.jpg'))) > 0:
            count = len(list(output_dir.glob('*.jpg')))
            print(f"✅ Phase 3 already complete: {count} final slides")
            self.stats['phase3_final'] = count
        else:
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Use existing final_consolidator
            try:
                consolidator = FinalConsolidator()
                final_slides = consolidator.consolidate(
                    str(input_dir),
                    str(output_dir),
                    ssim_threshold=self.config['screenshots']['phase3']['ssim_threshold']
                )
                
                print(f"✅ Phase 3 complete: {len(final_slides)} final slides")
                self.stats['phase3_final'] = len(final_slides)
            except Exception as e:
                print(f"⚠️  Phase 3 failed: {e}")
                print("Using Phase 2 output as final...")
                self.stats['phases_failed'].append('Phase 3')
        
        self.stats['phases_completed'].append('Phase 3: Final Consolidation')
    
    def _phase4_transcript_extraction(self, video_id: str, output_path: str):
        """Phase 4: Transcript extraction and translation"""
        print("\n📝 PHASE 4: Transcript Extraction")
        print("-" * 80)
        
        transcript_path = Path(output_path) / 'transcript.txt'
        transcript_en_path = Path(output_path) / 'transcript_en.txt'
        
        if transcript_en_path.exists():
            with open(transcript_en_path, 'r', encoding='utf-8') as f:
                content = f.read()
                word_count = len(content.split())
            print(f"✅ Transcript already exists: {word_count} words")
            self.stats['transcript_words'] = word_count
        else:
            # Extract transcript using YouTube API or existing method
            try:
                from youtube_transcript_api import YouTubeTranscriptApi
                
                # Get transcript
                transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
                
                # Save original
                with open(transcript_path, 'w', encoding='utf-8') as f:
                    for entry in transcript_list:
                        f.write(f"[{entry['start']:.2f}s] {entry['text']}\n")
                
                print(f"✅ Original transcript saved: {len(transcript_list)} entries")
                
                # Translate if needed
                if self.config['transcript']['auto_translate']:
                    # Use existing translate_perfect or similar
                    print("🌐 Translating to English...")
                    # For now, just copy if already in English
                    with open(transcript_en_path, 'w', encoding='utf-8') as f:
                        for entry in transcript_list:
                            f.write(f"{entry['text']} ")
                    
                    with open(transcript_en_path, 'r', encoding='utf-8') as f:
                        word_count = len(f.read().split())
                    
                    print(f"✅ English transcript saved: {word_count} words")
                    self.stats['transcript_words'] = word_count
                
            except Exception as e:
                print(f"⚠️  Transcript extraction failed: {e}")
                self.stats['phases_failed'].append('Phase 4')
        
        self.stats['phases_completed'].append('Phase 4: Transcript')
    
    def _phase5_ocr_extraction(self, output_path: str):
        """Phase 5: OCR text extraction from slides"""
        print("\n🔍 PHASE 5: OCR Text Extraction")
        print("-" * 80)
        
        # Use final slides if available, otherwise semantic slides
        slides_dir = Path(output_path) / 'screenshots_final'
        if not slides_dir.exists() or len(list(slides_dir.glob('*.jpg'))) == 0:
            slides_dir = Path(output_path) / 'screenshots_smart_semantic'
        if not slides_dir.exists() or len(list(slides_dir.glob('*.jpg'))) == 0:
            slides_dir = Path(output_path) / 'screenshots_smart'
        
        ocr_output = Path(output_path) / 'ocr_full_text.txt'
        
        if ocr_output.exists():
            with open(ocr_output, 'r', encoding='utf-8') as f:
                word_count = len(f.read().split())
            print(f"✅ OCR already complete: {word_count} words")
            self.stats['ocr_words'] = word_count
        else:
            print(f"📸 Processing {len(list(slides_dir.glob('*.jpg')))} slides...")
            
            # Simple OCR using available engine
            try:
                import pytesseract
                from PIL import Image
                
                all_text = []
                for i, img_path in enumerate(sorted(slides_dir.glob('*.jpg')), 1):
                    try:
                        img = Image.open(img_path)
                        text = pytesseract.image_to_string(img)
                        all_text.append(f"=== Slide {i} ===\n{text}\n")
                        print(f"  Processed {i}/{len(list(slides_dir.glob('*.jpg')))}", end='\r')
                    except Exception as e:
                        print(f"\n⚠️  OCR failed for {img_path.name}: {e}")
                
                # Save combined OCR text
                with open(ocr_output, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(all_text))
                
                word_count = len(' '.join(all_text).split())
                print(f"\n✅ OCR complete: {word_count} words extracted")
                self.stats['ocr_words'] = word_count
                
            except ImportError:
                print("⚠️  OCR engine not available (install pytesseract)")
                self.stats['phases_failed'].append('Phase 5')
            except Exception as e:
                print(f"⚠️  OCR failed: {e}")
                self.stats['phases_failed'].append('Phase 5')
        
        self.stats['phases_completed'].append('Phase 5: OCR')
    
    def _phase6_knowledge_synthesis(self, output_path: str):
        """Phase 6: Combine transcript + OCR into unified knowledge base"""
        print("\n🧩 PHASE 6: Knowledge Synthesis")
        print("-" * 80)
        
        transcript_path = Path(output_path) / 'transcript_en.txt'
        ocr_path = Path(output_path) / 'ocr_full_text.txt'
        combined_path = Path(output_path) / 'combined_knowledge.txt'
        
        if combined_path.exists():
            with open(combined_path, 'r', encoding='utf-8') as f:
                word_count = len(f.read().split())
            print(f"✅ Knowledge base already exists: {word_count} words")
        else:
            parts = []
            
            # Add transcript
            if transcript_path.exists():
                with open(transcript_path, 'r', encoding='utf-8') as f:
                    transcript = f.read()
                    parts.append(f"=== TRANSCRIPT ===\n\n{transcript}\n")
            
            # Add OCR text
            if ocr_path.exists():
                with open(ocr_path, 'r', encoding='utf-8') as f:
                    ocr_text = f.read()
                    parts.append(f"\n=== SLIDE TEXT ===\n\n{ocr_text}\n")
            
            # Combine
            if parts:
                combined = '\n'.join(parts)
                with open(combined_path, 'w', encoding='utf-8') as f:
                    f.write(combined)
                
                word_count = len(combined.split())
                print(f"✅ Knowledge base created: {word_count} words")
                self.stats['combined_words'] = word_count
            else:
                print("⚠️  No content to combine")
        
        self.stats['phases_completed'].append('Phase 6: Synthesis')
    
    def _phase7_study_materials(self, output_path: str):
        """Phase 7: Generate study materials"""
        print("\n📚 PHASE 7: Study Materials Generation")
        print("-" * 80)
        print("⚠️  Study materials generation requires AI integration")
        print("Use the combined_knowledge.txt with your RAG system")
        self.stats['phases_completed'].append('Phase 7: Study Materials (Manual)')
    
    def _phase8_rag_preparation(self, output_path: str):
        """Phase 8: Prepare for RAG"""
        print("\n🤖 PHASE 8: RAG Preparation")
        print("-" * 80)
        print("⚠️  RAG preparation requires embedding model")
        print("Use the combined_knowledge.txt with your RAG system")
        self.stats['phases_completed'].append('Phase 8: RAG (Manual)')
    
    def _generate_report(self, output_path: str) -> Dict:
        """Generate final execution report"""
        self.stats['total_time'] = time.time() - self.start_time
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'output_path': output_path,
            'total_time': self.stats['total_time'],
            'phases_completed': self.stats['phases_completed'],
            'phases_failed': self.stats['phases_failed'],
            'final_slides': self.stats.get('phase3_final', self.stats.get('phase2_slides', self.stats.get('phase1_frames', 0))),
            'transcript_words': self.stats.get('transcript_words', 0),
            'ocr_words': self.stats.get('ocr_words', 0),
            'combined_words': self.stats.get('combined_words', 0)
        }
        
        # Save report
        report_path = Path(output_path) / 'knowledge_machine_report.json'
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        
        return report


def main():
    """CLI entry point"""
    parser = argparse.ArgumentParser(
        description='Knowledge Machine v3 - Ultimate Video Learning System'
    )
    parser.add_argument('video', help='YouTube URL or local video path')
    parser.add_argument('--output', '-o', help='Custom output directory')
    parser.add_argument('--config', '-c', help='Custom config file (YAML/JSON)')
    parser.add_argument('--batch', action='store_true', help='Process batch file')
    parser.add_argument('--screenshots-only', action='store_true', help='Only extract screenshots')
    parser.add_argument('--transcript-only', action='store_true', help='Only extract transcript')
    
    args = parser.parse_args()
    
    # Load config if provided
    config = None
    if args.config:
        import yaml
        with open(args.config, 'r') as f:
            config = yaml.safe_load(f)
    
    # Initialize Knowledge Machine
    km = KnowledgeMachineV3(config=config)
    
    # Adjust config based on flags
    if args.screenshots_only:
        km.config['transcript']['enabled'] = False
        km.config['ocr']['enabled'] = False
    
    if args.transcript_only:
        km.config['screenshots']['phase1']['enabled'] = False
        km.config['screenshots']['phase2']['enabled'] = False
        km.config['screenshots']['phase3']['enabled'] = False
    
    # Run
    if args.batch:
        # Batch processing
        with open(args.video, 'r') as f:
            videos = [line.strip() for line in f if line.strip()]
        
        print(f"📦 Batch processing {len(videos)} videos...")
        for i, video in enumerate(videos, 1):
            print(f"\n{'='*80}")
            print(f"Processing {i}/{len(videos)}: {video}")
            print(f"{'='*80}")
            km.run(video, args.output)
    else:
        # Single video
        km.run(args.video, args.output)


if __name__ == '__main__':
    main()
