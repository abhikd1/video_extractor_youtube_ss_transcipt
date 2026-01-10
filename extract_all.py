"""
ZERO-LOSS YOUTUBE VIDEO EXTRACTOR
Complete automation for transcript + visual + metadata extraction
"""

import os
import json
import sys
from pathlib import Path
from datetime import datetime

try:
    from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound
except ImportError:
    print("[INFO] Installing youtube-transcript-api...")
    os.system("pip install youtube-transcript-api")
    from youtube_transcript_api import YouTubeTranscriptApi

try:
    import yt_dlp
except ImportError:
    print("[INFO] Installing yt-dlp...")
    os.system("pip install yt-dlp")
    import yt_dlp


class VideoExtractor:
    """Extract ALL data from YouTube videos with zero loss"""
    
    def __init__(self, url, output_dir="extracted_videos"):
        self.url = url
        self.video_id = self.extract_video_id(url)
        self.output_dir = Path(output_dir) / self.video_id
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.data = {
            "url": url,
            "video_id": self.video_id,
            "extracted_at": datetime.now().isoformat(),
            "transcript": None,
            "metadata": None,
            "chapters": [],
            "screenshots_dir": str(self.output_dir / "screenshots"),
            "status": "initialized"
        }
    
    def extract_video_id(self, url):
        """Extract video ID from various YouTube URL formats"""
        if "youtu.be/" in url:
            return url.split("youtu.be/")[1].split("?")[0]
        elif "watch?v=" in url:
            return url.split("watch?v=")[1].split("&")[0]
        else:
            return url
    
    def extract_transcript(self):
        """Get full transcript with timestamps - supports any language + translation"""
        print(f"[INFO] Extracting transcript for {self.video_id}...")
        
        try:
            # Get list of available transcripts
            transcript_api = YouTubeTranscriptApi()
            transcript_list_obj = transcript_api.list(self.video_id)
            
            # Try to find English transcript first
            try:
                transcript_data = transcript_list_obj.find_transcript(['en'])
                fetched = transcript_data.fetch()
                transcript_list = fetched.snippets  # Use .snippets attribute
                decoded_language = 'en'
                print(f"[OK] Found English transcript")
            except:
                # Get any available transcript (try common languages)
                try:
                    transcript_data = transcript_list_obj.find_generated_transcript(['hi', 'es', 'fr', 'de', 'ja', 'ko', 'zh', 'ar', 'pt', 'ru'])
                    fetched = transcript_data.fetch()
                    transcript_list = fetched.snippets  # Use .snippets attribute
                    detected_language = transcript_data.language_code
                    print(f"[OK] Found transcript in: {detected_language}")
                    
                    # Get English translation
                    try:
                        translated_data = transcript_data.translate('en')
                        translated_fetched = translated_data.fetch()
                        translated_fetched = translated_data.fetch()
                        translated_list = translated_fetched.snippets  # Use .snippets attribute
                        print(f"[OK] Translated to English")
                        
                        # Save translated version
                        self._save_transcript_data(translated_list, suffix="_english")
                    except Exception as trans_error:
                        print(f"[WARN] Translation not available: {trans_error}")
                
                except Exception as lang_error:
                    print(f"[ERROR] Could not find any transcript: {lang_error}")
                    self.data['transcript'] = "NOT_AVAILABLE"
                    return False
            
            # Save original transcript
            self._save_transcript_data(transcript_list, suffix=f"_{detected_language}")
            
            # Also save as generic transcript.txt
            self._save_transcript_data(transcript_list, suffix="")
            
            # Store in data object
            formatted_transcript = []
            for entry in transcript_list:
                formatted_transcript.append({
                    "timestamp": self.format_timestamp(entry.start),
                    "start_seconds": entry.start,
                    "duration": entry.duration,
                    "text": entry.text
                })
            
            self.data['transcript'] = formatted_transcript
            self.data['transcript_language'] = detected_language
            
            self.data['transcript_language'] = detected_language
            
            print(f"[OK] Transcript saved: {len(transcript_list)} segments ({detected_language})")
            return True
            
        except (TranscriptsDisabled, NoTranscriptFound) as e:
            print(f"[ERROR] No transcript available: {e}")
            self.data['transcript'] = "NOT_AVAILABLE"
            return False
        except Exception as e:
            print(f"[ERROR] Error extracting transcript: {e}")
            self.data['transcript'] = f"ERROR: {str(e)}"
            return False
    
    def _save_transcript_data(self, transcript_list, suffix=""):
        """Helper method to save transcript with optional suffix"""
        formatted_transcript = []
        full_text = []
        
        for entry in transcript_list:
            timestamp = self.format_timestamp(entry.start)
            text = entry.text
            formatted_transcript.append({
                "timestamp": timestamp,
                "start_seconds": entry.start,
                "duration": entry.duration,
                "text": text
            })
            full_text.append(f"[{timestamp}] {text}")
        
        # Save text file
        transcript_file = self.output_dir / f"transcript{suffix}.txt"
        with open(transcript_file, 'w', encoding='utf-8') as f:
            f.write("\n".join(full_text))
        
        # Save JSON file
        transcript_json = self.output_dir / f"transcript{suffix}.json"
        with open(transcript_json, 'w', encoding='utf-8') as f:
            json.dump(formatted_transcript, f, indent=2, ensure_ascii=False)
    
    def extract_metadata(self):
        """Get video metadata, chapters, description"""
        print(f"[INFO] Extracting metadata for {self.video_id}...")
        
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)
                
                metadata = {
                    "title": info.get('title'),
                    "description": info.get('description'),
                    "duration": info.get('duration'),
                    "duration_formatted": self.format_timestamp(info.get('duration', 0)),
                    "upload_date": info.get('upload_date'),
                    "uploader": info.get('uploader'),
                    "channel": info.get('channel'),
                    "view_count": info.get('view_count'),
                    "like_count": info.get('like_count'),
                    "tags": info.get('tags', []),
                    "categories": info.get('categories', []),
                }
                
                # Extract chapters if available
                chapters = info.get('chapters', [])
                if chapters:
                    self.data['chapters'] = [
                        {
                            "title": ch.get('title'),
                            "start_time": ch.get('start_time'),
                            "end_time": ch.get('end_time'),
                            "timestamp": self.format_timestamp(ch.get('start_time', 0))
                        }
                        for ch in chapters
                    ]
                
                self.data['metadata'] = metadata
                
                # Save metadata
                metadata_file = self.output_dir / "metadata.json"
                with open(metadata_file, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, indent=2, ensure_ascii=False)
                
                # Save chapters separately
                if self.data['chapters']:
                    chapters_file = self.output_dir / "chapters.txt"
                    with open(chapters_file, 'w', encoding='utf-8') as f:
                        for ch in self.data['chapters']:
                            f.write(f"{ch['timestamp']} - {ch['title']}\n")
                
                # Sanitize title for printing (remove non-encodable chars)
                safe_title = metadata['title'].encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding)
                
                print(f"[OK] Metadata extracted: {safe_title}")
                print(f"   Duration: {metadata['duration_formatted']}")
                print(f"   Chapters: {len(self.data['chapters'])}")
                return True
                
        except Exception as e:
            print(f"[ERROR] Error extracting metadata: {e}")
            self.data['metadata'] = None  # Set to None instead of error string to avoid TypeError
            return False
    
    def download_video(self, quality='480p'):
        """Download video for frame extraction"""
        print(f"[INFO] Downloading video (quality: {quality})...")
        
        video_file = self.output_dir / f"{self.video_id}.mp4"
        
        # Quality mapping
        quality_map = {
            '480p': 480,
            '720p': 720,
            '1080p': 1080
        }
        max_height = quality_map.get(quality, 480)
        
        ydl_opts = {
            # Try to get single file format first (no merging needed)
            # If not available, merge video+audio
            'format': f'best[height<={max_height}][ext=mp4]/bestvideo[height<={max_height}]+bestaudio/best[height<={max_height}]',
            'outtmpl': str(video_file),
            'quiet': False,
            'merge_output_format': 'mp4',
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([self.url])
            
            
            print(f"[OK] Video downloaded: {video_file}")
            self.data['video_file'] = str(video_file)
            return True
            
        except Exception as e:
            print(f"[ERROR] Error downloading video: {e}")
            return False
    
    def extract_frames(self, interval_seconds=10):
        """Extract frames using ffmpeg (if available)"""
        print(f"[INFO] Extracting frames (every {interval_seconds}s)...")
        
        video_file = self.output_dir / "video.mp4"
        if not video_file.exists():
            print("[ERROR] Video file not found. Run download_video() first.")
            return False
        
        screenshots_dir = self.output_dir / "screenshots"
        screenshots_dir.mkdir(exist_ok=True)
        
        # Check if ffmpeg is available
        ffmpeg_check = os.system("ffmpeg -version > nul 2>&1")
        # Check if ffmpeg is available
        ffmpeg_check = os.system("ffmpeg -version > nul 2>&1")
        if ffmpeg_check != 0:
            print("[WARN] FFmpeg not found. Install from: https://ffmpeg.org/download.html")
            print("   Or use manual screenshot method instead.")
            return False
        
        # Extract frames
        output_pattern = screenshots_dir / "frame_%04d.jpg"
        cmd = f'ffmpeg -i "{video_file}" -vf "fps=1/{interval_seconds}" "{output_pattern}" -y'
        
        result = os.system(cmd)
        
        if result == 0:
            frame_count = len(list(screenshots_dir.glob("*.jpg")))
            print(f"[OK] Extracted {frame_count} frames")
            return True
        else:
            print("[ERROR] Frame extraction failed")
            return False
    
    def format_timestamp(self, seconds):
        """Convert seconds to HH:MM:SS format"""
        if seconds is None:
            return "00:00:00"
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def save_summary(self):
        """Save complete extraction summary"""
        summary_file = self.output_dir / "extraction_summary.json"
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
        
        print(f"\n[OK] Summary saved: {summary_file}")
        
        # Create human-readable summary
        readme_file = self.output_dir / "README.txt"
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write(f"VIDEO EXTRACTION SUMMARY\n")
            f.write(f"=" * 50 + "\n\n")
            f.write(f"URL: {self.url}\n")
            f.write(f"Video ID: {self.video_id}\n")
            f.write(f"Extracted: {self.data['extracted_at']}\n\n")
            
            if self.data['metadata']:
                meta = self.data['metadata']
                f.write(f"Title: {meta.get('title', 'N/A')}\n")
                f.write(f"Duration: {meta.get('duration_formatted', 'N/A')}\n")
                f.write(f"Channel: {meta.get('channel', 'N/A')}\n")
                f.write(f"Views: {meta.get('view_count', 'N/A'):,}\n\n")
            
            f.write(f"FILES EXTRACTED:\n")
            f.write(f"- transcript.txt (timestamped)\n")
            f.write(f"- transcript.json (structured)\n")
            f.write(f"- metadata.json (full details)\n")
            if self.data['chapters']:
                f.write(f"- chapters.txt ({len(self.data['chapters'])} chapters)\n")
            f.write(f"- screenshots/ (video frames)\n")
        
        print(f"[OK] README saved: {readme_file}")
    
    def extract_all(self, download_video=False, extract_frames=False):
        """Run complete extraction pipeline"""
        print(f"\n{'='*60}")
        print(f"STARTING ZERO-LOSS EXTRACTION")
        print(f"{'='*60}\n")
        
        # Step 1: Metadata
        self.extract_metadata()
        
        # Step 2: Transcript
        self.extract_transcript()
        
        # Step 3: Video download (optional)
        if download_video:
            self.download_video()
            
            # Step 4: Frame extraction (optional)
            if extract_frames:
                self.extract_frames()
        
        # Step 5: Save summary
        self.save_summary()
        
        # Step 5: Save summary
        self.save_summary()
        
        print(f"\n{'='*60}")
        print(f"EXTRACTION COMPLETE")
        print(f"Output directory: {self.output_dir}")
        print(f"{'='*60}\n")
        
        return self.data


def process_multiple_videos(urls, download_video=False, extract_frames=False):
    """Process multiple videos in batch"""
    results = []
    
    print(f"\nProcessing {len(urls)} videos...\n")
    
    for i, url in enumerate(urls, 1):
        print(f"\n{'#'*60}")
        print(f"VIDEO {i}/{len(urls)}")
        print(f"{'#'*60}")
        
        try:
            extractor = VideoExtractor(url)
            result = extractor.extract_all(download_video, extract_frames)
            results.append(result)
        except Exception as e:
            print(f"[ERROR] Failed to process {url}: {e}")
            results.append({"url": url, "error": str(e)})
    
    # Save batch summary
    batch_summary = Path("extracted_videos") / "batch_summary.json"
    with open(batch_summary, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    with open(batch_summary, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*60}")
    print(f"BATCH PROCESSING COMPLETE")
    print(f"Processed: {len(results)} videos")
    print(f"Summary: {batch_summary}")
    print(f"{'='*60}\n")
    
    return results


if __name__ == "__main__":
    print("\n" + "="*60)
    print("ZERO-LOSS YOUTUBE VIDEO EXTRACTOR")
    print("Extracts: Transcript + Metadata + Chapters + Frames")
    print("="*60 + "\n")
    
    # Check command line arguments
    if len(sys.argv) > 1:
        urls = sys.argv[1:]
        process_multiple_videos(urls, download_video=False, extract_frames=False)
    else:
        print("USAGE:")
        print("  python extract_all.py <URL1> <URL2> ...")
        print("\nEXAMPLE:")
        print('  python extract_all.py "https://youtube.com/watch?v=abc123"')
        print("\nOr edit this file to add URLs directly.\n")
        
        # Example usage (uncomment and add your URLs)
        # urls = [
        #     "https://youtube.com/watch?v=VIDEO_ID_1",
        #     "https://youtube.com/watch?v=VIDEO_ID_2",
        # ]
        # process_multiple_videos(urls)
