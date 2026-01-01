"""
EXAMPLE USAGE SCRIPTS
Copy and modify these for your specific use cases
"""

# ============================================================================
# EXAMPLE 1: Extract transcripts from a learning playlist
# ============================================================================

from extract_all import process_multiple_videos

# Your video URLs
learning_videos = [
    "https://youtube.com/watch?v=VIDEO_ID_1",
    "https://youtube.com/watch?v=VIDEO_ID_2",
    "https://youtube.com/watch?v=VIDEO_ID_3",
]

# Fast extraction (transcript + metadata only)
results = process_multiple_videos(
    learning_videos,
    download_video=False,
    extract_frames=False
)

print(f"✅ Extracted {len(results)} videos")


# ============================================================================
# EXAMPLE 2: Extract complete data from a coding tutorial
# ============================================================================

from extract_all import VideoExtractor
from ocr_processor import process_video_screenshots

tutorial_url = "https://youtube.com/watch?v=TUTORIAL_ID"

# Complete extraction
extractor = VideoExtractor(tutorial_url)
extractor.extract_all(download_video=True, extract_frames=True)

# Run OCR on code screenshots
process_video_screenshots(extractor.video_id)

print(f"✅ Complete extraction done: {extractor.output_dir}")


# ============================================================================
# EXAMPLE 3: Extract only transcripts for quick reading
# ============================================================================

from extract_all import VideoExtractor

urls = [
    "https://youtube.com/watch?v=VIDEO1",
    "https://youtube.com/watch?v=VIDEO2",
]

for url in urls:
    extractor = VideoExtractor(url)
    extractor.extract_transcript()
    extractor.extract_metadata()
    
    # Read the transcript
    transcript_file = extractor.output_dir / "transcript.txt"
    with open(transcript_file, 'r', encoding='utf-8') as f:
        print(f"\n{'='*60}")
        print(f"TRANSCRIPT: {extractor.data['metadata']['title']}")
        print(f"{'='*60}")
        print(f.read()[:500])  # First 500 characters


# ============================================================================
# EXAMPLE 4: Extract frames at custom intervals
# ============================================================================

from extract_all import VideoExtractor

url = "https://youtube.com/watch?v=VIDEO_ID"

extractor = VideoExtractor(url)
extractor.extract_metadata()
extractor.download_video()

# Extract frame every 5 seconds (for fast-paced content)
extractor.extract_frames(interval_seconds=5)

# Or every 30 seconds (for talking-head videos)
# extractor.extract_frames(interval_seconds=30)


# ============================================================================
# EXAMPLE 5: Batch process and create summary report
# ============================================================================

from extract_all import VideoExtractor
from pathlib import Path
import json

urls = [
    "https://youtube.com/watch?v=VIDEO1",
    "https://youtube.com/watch?v=VIDEO2",
    "https://youtube.com/watch?v=VIDEO3",
]

summary_report = []

for url in urls:
    extractor = VideoExtractor(url)
    extractor.extract_transcript()
    extractor.extract_metadata()
    
    # Create summary
    summary = {
        "url": url,
        "title": extractor.data['metadata']['title'],
        "duration": extractor.data['metadata']['duration_formatted'],
        "transcript_length": len(extractor.data['transcript']) if extractor.data['transcript'] else 0,
        "output_dir": str(extractor.output_dir)
    }
    
    summary_report.append(summary)

# Save report
report_file = Path("extracted_videos") / "batch_report.json"
with open(report_file, 'w', encoding='utf-8') as f:
    json.dump(summary_report, f, indent=2)

print(f"✅ Report saved: {report_file}")


# ============================================================================
# EXAMPLE 6: Extract and immediately send to AI for processing
# ============================================================================

from extract_all import VideoExtractor

url = "https://youtube.com/watch?v=VIDEO_ID"

# Extract
extractor = VideoExtractor(url)
extractor.extract_all(download_video=False, extract_frames=False)

# Load transcript
transcript_file = extractor.output_dir / "transcript.txt"
with open(transcript_file, 'r', encoding='utf-8') as f:
    transcript = f.read()

# Now you can send 'transcript' to Claude/GPT for:
# - Summarization
# - Q&A
# - Note generation
# - Concept extraction

print(f"✅ Transcript ready for AI processing ({len(transcript)} characters)")
print(f"   Send to your AI with a prompt like:")
print(f'   "Summarize this video transcript in bullet points: {transcript[:200]}..."')


# ============================================================================
# EXAMPLE 7: Search across multiple video transcripts
# ============================================================================

from extract_all import VideoExtractor
from pathlib import Path
import re

# First, extract all videos
urls = [
    "https://youtube.com/watch?v=VIDEO1",
    "https://youtube.com/watch?v=VIDEO2",
]

for url in urls:
    extractor = VideoExtractor(url)
    extractor.extract_all(download_video=False, extract_frames=False)

# Then search
search_term = "machine learning"
base_dir = Path("extracted_videos")

print(f"\n🔍 Searching for: '{search_term}'\n")

for video_dir in base_dir.iterdir():
    if not video_dir.is_dir():
        continue
    
    transcript_file = video_dir / "transcript.txt"
    if transcript_file.exists():
        with open(transcript_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
            # Find matches
            matches = re.finditer(search_term, content, re.IGNORECASE)
            match_count = len(list(re.finditer(search_term, content, re.IGNORECASE)))
            
            if match_count > 0:
                metadata_file = video_dir / "metadata.json"
                if metadata_file.exists():
                    import json
                    with open(metadata_file, 'r') as mf:
                        meta = json.load(mf)
                        print(f"✅ Found {match_count} matches in: {meta['title']}")


# ============================================================================
# EXAMPLE 8: Create a study guide from multiple videos
# ============================================================================

from extract_all import VideoExtractor
from pathlib import Path

urls = [
    "https://youtube.com/watch?v=VIDEO1",
    "https://youtube.com/watch?v=VIDEO2",
]

study_guide = []

for url in urls:
    extractor = VideoExtractor(url)
    extractor.extract_all(download_video=False, extract_frames=False)
    
    # Add to study guide
    study_guide.append({
        "title": extractor.data['metadata']['title'],
        "duration": extractor.data['metadata']['duration_formatted'],
        "chapters": extractor.data['chapters'],
        "transcript_file": str(extractor.output_dir / "transcript.txt"),
        "key_topics": []  # You can extract this with AI
    })

# Save study guide
guide_file = Path("extracted_videos") / "study_guide.json"
with open(guide_file, 'w', encoding='utf-8') as f:
    import json
    json.dump(study_guide, f, indent=2)

print(f"✅ Study guide created: {guide_file}")
