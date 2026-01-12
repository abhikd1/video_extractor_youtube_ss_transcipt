from youtube_transcript_api import YouTubeTranscriptApi
import sys

video_id = sys.argv[1] if len(sys.argv) > 1 else 'VwvKo-D16ns'
print(f"Checking for {video_id}...")
try:
    # Try instance method
    api = YouTubeTranscriptApi()
    ts = api.list(video_id)
    print("Success with instance.list()")
    for t in ts:
        print(f" - {t.language} ({t.language_code}) [Generated: {t.is_generated}]")
except Exception as e:
    print(f"Failed instance.list(): {e}")

try:
    # Try class method (standard)
    ts = YouTubeTranscriptApi.get_transcript(video_id)
    print("Success with get_transcript")
except Exception as e:
    print(f"Failed get_transcript: {e}")
