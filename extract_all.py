import subprocess
import re
from pathlib import Path

def extract_all(url: str):
    # Robust video_id extraction for both youtu.be and youtube.com
    if "v=" in url:
        video_id = url.split("v=")[-1].split("&")[0]
    else:
        video_id = url.split("/")[-1].split("?")[0]
        
    base = Path("runs") / video_id

    (base / "video").mkdir(parents=True, exist_ok=True)
    (base / "frames").mkdir(parents=True, exist_ok=True)

    video_path = base / "video" / "video.mp4"

    if not video_path.exists():
        subprocess.run(
            ["yt-dlp", "-f", "mp4", "-o", str(video_path), url],
            check=True
        )

    return {
        "base": base,
        "video": video_path,
        "frames": base / "frames"
    }
