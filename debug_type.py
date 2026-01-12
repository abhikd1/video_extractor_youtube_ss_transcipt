from youtube_transcript_api import YouTubeTranscriptApi
import sys

video_id = sys.argv[1] if len(sys.argv) > 1 else 'VwvKo-D16ns'
print(f"Checking for {video_id}...")
try:
    api = YouTubeTranscriptApi()
    ts = api.list(video_id)
    t = ts.find_transcript(['hi'])
    data = t.fetch()
    print(f"Type of data: {type(data)}")
    if len(data) > 0:
        print(f"Type of first entry: {type(data[0])}")
        print(f"First entry: {data[0]}")
        try:
            print(f"Access via ['start']: {data[0]['start']}")
        except Exception as e:
            print(f"Failed ['start']: {e}")
        try:
            print(f"Access via .start: {data[0].start}")
        except Exception as e:
            print(f"Failed .start: {e}")
except Exception as e:
    print(f"Failed: {e}")
