from youtube_transcript_api import YouTubeTranscriptApi
import sys

video_id = 'XMl7gFWOkRg'
try:
    print(f"Checking transcripts for {video_id}...")
    transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
    for transcript in transcript_list:
        print(f" - {transcript.language} ({transcript.language_code}) [Generated: {transcript.is_generated}]")
except Exception as e:
    print(f"Error: {e}")
