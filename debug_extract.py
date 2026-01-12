from extract_all import VideoExtractor
import sys

video_id = sys.argv[1] if len(sys.argv) > 1 else 'VwvKo-D16ns'
print(f"Testing extraction for {video_id}...")
extractor = VideoExtractor(f"https://youtu.be/{video_id}")
success = extractor.extract_transcript()
print(f"Success: {success}")
print(f"Data status: {extractor.data.get('transcript', 'NONE')[:100]}")
