from youtube_transcript_api import YouTubeTranscriptApi
import sys

video_id = sys.argv[1] if len(sys.argv) > 1 else 'VwvKo-D16ns'
print(f"Checking for {video_id}...")
try:
    # Try the most common two methods
    try:
        ts = YouTubeTranscriptApi.list_transcripts(video_id)
        print("Success with list_transcripts")
    except AttributeError:
        print("list_transcripts not found, trying .list()")
        ts = YouTubeTranscriptApi.list(video_id)
        print("Success with .list()")
    
    for t in ts:
        print(f" - {t.language} ({t.language_code}) [Generated: {t.is_generated}]")
except Exception as e:
    print(f"Failed: {e}")
