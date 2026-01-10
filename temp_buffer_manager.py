import json
import os
import subprocess
from pathlib import Path
from typing import List, Optional, Dict
from dataclasses import dataclass
import shutil


@dataclass
class BufferConfig:
    resolution: str = "320x180"
    fps: float = 0.1
    quality: int = 5
    format: str = "jpg"


class TempBufferManager:
    def __init__(self, video_id: str, base_path: str = "extracted_videos"):
        self.video_id = video_id
        self.video_path = Path(base_path) / video_id
        self.buffer_dir = self.video_path / ".temp_visual_buffer"
        self.config = BufferConfig()
        self.backup_created = False

    def create_backup(self, video_file_path: str) -> Dict[str, any]:
        if not Path(video_file_path).exists():
            raise FileNotFoundError(f"Video file not found: {video_file_path}")
        
        self.buffer_dir.mkdir(parents=True, exist_ok=True)
        
        output_pattern = str(self.buffer_dir / "frame_%06d.jpg")
        
        ffmpeg_cmd = [
            "ffmpeg",
            "-i", video_file_path,
            "-vf", f"fps={self.config.fps},scale={self.config.resolution}",
            "-q:v", str(self.config.quality),
            "-y",
            output_pattern
        ]
        
        try:
            result = subprocess.run(
                ffmpeg_cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=600
            )
            
            self.backup_created = True
            
            frames = list(self.buffer_dir.glob("frame_*.jpg"))
            total_size = sum(f.stat().st_size for f in frames)
            
            return {
                "status": "success",
                "frame_count": len(frames),
                "total_size_mb": total_size / (1024 * 1024),
                "buffer_dir": str(self.buffer_dir)
            }
            
        except subprocess.TimeoutExpired:
            raise RuntimeError("FFmpeg backup creation timed out after 10 minutes")
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"FFmpeg failed: {e.stderr}")

    def extract_missing_frames(self, timestamps: List[float], video_file_path: str) -> List[Dict[str, any]]:
        if not timestamps:
            return []
        
        if not Path(video_file_path).exists():
            raise FileNotFoundError(f"Video file not found: {video_file_path}")
        
        output_dir = self.video_path / "screenshots_smart"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        extracted_frames = []
        
        for timestamp in timestamps:
            output_file = output_dir / f"frame_{timestamp:.1f}.jpg".replace(".", "_")
            
            ffmpeg_cmd = [
                "ffmpeg",
                "-ss", str(timestamp),
                "-i", video_file_path,
                "-vframes", "1",
                "-q:v", "2",
                "-y",
                str(output_file)
            ]
            
            try:
                subprocess.run(
                    ffmpeg_cmd,
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=30
                )
                
                extracted_frames.append({
                    "timestamp": timestamp,
                    "path": str(output_file),
                    "size_kb": output_file.stat().st_size / 1024
                })
                
            except subprocess.CalledProcessError as e:
                print(f"Failed to extract frame at {timestamp}s: {e.stderr}")
                continue
            except subprocess.TimeoutExpired:
                print(f"Timeout extracting frame at {timestamp}s")
                continue
        
        return extracted_frames

    def get_backup_frame_at_timestamp(self, timestamp: float) -> Optional[str]:
        if not self.buffer_dir.exists():
            return None
        
        frame_index = int(timestamp * self.config.fps) + 1
        
        frame_file = self.buffer_dir / f"frame_{frame_index:06d}.jpg"
        
        if frame_file.exists():
            return str(frame_file)
        
        frames = sorted(self.buffer_dir.glob("frame_*.jpg"))
        if not frames:
            return None
        
        frame_times = []
        for f in frames:
            try:
                idx = int(f.stem.replace("frame_", ""))
                frame_time = (idx - 1) / self.config.fps
                frame_times.append((frame_time, f))
            except ValueError:
                continue
        
        if not frame_times:
            return None
        
        closest = min(frame_times, key=lambda x: abs(x[0] - timestamp))
        
        if abs(closest[0] - timestamp) <= 10:
            return str(closest[1])
        
        return None

    def delete_backup(self) -> Dict[str, any]:
        if not self.buffer_dir.exists():
            return {
                "status": "no_backup",
                "message": "No backup directory found"
            }
        
        try:
            frames_before = len(list(self.buffer_dir.glob("frame_*.jpg")))
            total_size_before = sum(f.stat().st_size for f in self.buffer_dir.glob("frame_*.jpg"))
            
            shutil.rmtree(self.buffer_dir)
            
            self.backup_created = False
            
            return {
                "status": "deleted",
                "frames_deleted": frames_before,
                "space_freed_mb": total_size_before / (1024 * 1024)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to delete backup: {str(e)}"
            }

    def get_backup_info(self) -> Dict[str, any]:
        if not self.buffer_dir.exists():
            return {
                "exists": False,
                "frame_count": 0,
                "total_size_mb": 0
            }
        
        frames = list(self.buffer_dir.glob("frame_*.jpg"))
        total_size = sum(f.stat().st_size for f in frames)
        
        return {
            "exists": True,
            "frame_count": len(frames),
            "total_size_mb": total_size / (1024 * 1024),
            "buffer_dir": str(self.buffer_dir),
            "config": {
                "resolution": self.config.resolution,
                "fps": self.config.fps,
                "quality": self.config.quality
            }
        }

    def cleanup_if_exists(self) -> None:
        if self.buffer_dir.exists():
            self.delete_backup()


def create_temp_backup(video_id: str, video_file_path: str, base_path: str = "extracted_videos") -> Dict[str, any]:
    manager = TempBufferManager(video_id, base_path)
    return manager.create_backup(video_file_path)


def extract_frames_for_gaps(video_id: str, timestamps: List[float], video_file_path: str, 
                            base_path: str = "extracted_videos") -> List[Dict[str, any]]:
    manager = TempBufferManager(video_id, base_path)
    return manager.extract_missing_frames(timestamps, video_file_path)


def cleanup_temp_backup(video_id: str, base_path: str = "extracted_videos") -> Dict[str, any]:
    manager = TempBufferManager(video_id, base_path)
    return manager.delete_backup()
