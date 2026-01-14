import subprocess
import os
from pathlib import Path

def extract_all(url: str):
    # Robust video_id extraction
    if "https://" in url or "http://" in url:
        if "v=" in url:
            video_id = url.split("v=")[-1].split("&")[0]
        elif "youtu.be/" in url:
            video_id = url.split("youtu.be/")[-1].split("?")[0]
        else:
            video_id = url.split("/")[-1].split("?")[0]
    else:
        # It's a local path
        path_obj = Path(url)
        # If it's already in a 'runs/ID/video/video.mp4' structure, try to find the ID
        if "runs" in path_obj.parts:
            idx = path_obj.parts.index("runs")
            if len(path_obj.parts) > idx + 1:
                video_id = path_obj.parts[idx+1]
            else:
                video_id = path_obj.stem
        else:
            video_id = path_obj.stem
            
    base = Path("runs") / video_id
    (base / "video").mkdir(parents=True, exist_ok=True)
    (base / "frames").mkdir(parents=True, exist_ok=True)
    
    video_path = base / "video" / "video.mp4"
    
    if not video_path.exists():
        clean_url = f"https://www.youtube.com/watch?v={video_id}"
        cookie_file = Path("cookies.txt")
        
        cmd = [
            "yt-dlp", 
            "-f", "bestvideo[height=480][ext=mp4]+bestaudio[ext=m4a]/best[height=480][ext=mp4]/best", 
            "--no-playlist",
            "--no-check-certificate",
            "-o", str(video_path),
            clean_url
        ]
        
        # Check if user provided manual cookies.txt (Most Reliable)
        if cookie_file.exists():
            print(f"--- Detected cookies.txt! Using it to bypass Bot Check ---")
            cmd.insert(5, "--cookies")
            cmd.insert(6, str(cookie_file))
        else:
            print(f"--- No cookies.txt found. Falling back to Chrome (Ensure Chrome is CLOSED!) ---")
            cmd.insert(5, "--cookies-from-browser")
            cmd.insert(6, "chrome")
        
        cmd.extend(["--retries", "10", "--fragment-retries", "10"])
        
        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError:
            if not cookie_file.exists():
                print("--- Chrome locked. Final attempt with Edge... ---")
                cmd[6] = "edge"
                subprocess.run(cmd, check=True)
            else:
                raise # If cookies.txt failed, something else is wrong
        
    return {
        "base": base,
        "video": video_path,
        "frames": base / "frames"
    }
