import json
import os
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Union
import requests
from dataclasses import dataclass


@dataclass
class CoverageResult:
    coverage_complete: bool
    missing_timestamps: List[float]
    confidence: float
    method_used: str
    details: Dict


class CoverageVerifier:
    def __init__(self, video_id: str, base_path: str = "extracted_videos"):
        self.video_id = video_id
        self.video_path = Path(base_path) / video_id
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        self.primary_model = "mixtral-8x7b-32768"
        self.fallback_model = "llama3-70b-8192"
        self.temperature = 0.2
        self.timestamp_window = 5.0

    def verify_coverage(self) -> CoverageResult:
        transcript_data = self._load_transcript()
        screenshots = self._load_screenshots()
        ocr_data = self._load_ocr()
        metadata = self._load_metadata()

        if self.groq_api_key:
            try:
                result = self._verify_with_groq(transcript_data, screenshots, ocr_data, metadata)
                if result:
                    return result
            except Exception as e:
                print(f"Groq verification failed: {e}, falling back to heuristics")

        return self._verify_with_heuristics(transcript_data, screenshots, ocr_data, metadata)

    def _load_transcript(self) -> Union[Dict, List]:
        transcript_path = self.video_path / "transcript.json"
        if not transcript_path.exists():
            raise FileNotFoundError(f"transcript.json not found at {transcript_path}")
        
        with open(transcript_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _load_screenshots(self) -> List[Dict]:
        screenshots_dir = self.video_path / "screenshots_smart"
        if not screenshots_dir.exists():
            return []
        
        screenshots = []
        for img_file in sorted(screenshots_dir.glob("*.jpg")) + sorted(screenshots_dir.glob("*.png")):
            filename = img_file.stem
            try:
                timestamp = float(filename.replace("frame_", "").replace("_", "."))
                screenshots.append({
                    "timestamp": timestamp,
                    "path": str(img_file)
                })
            except ValueError:
                continue
        
        return sorted(screenshots, key=lambda x: x["timestamp"])

    def _load_ocr(self) -> Optional[Dict]:
        ocr_path = self.video_path / "ocr_results.json"
        if not ocr_path.exists():
            return None
        
        try:
            with open(ocr_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return None

    def _load_metadata(self) -> Dict:
        metadata_path = self.video_path / "metadata.json"
        if not metadata_path.exists():
            return {}
        
        with open(metadata_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _get_video_duration(self, transcript_data: Union[Dict, List], metadata: Dict) -> float:
        if metadata.get("duration"):
            return float(metadata["duration"])
        
        if isinstance(transcript_data, list) and transcript_data:
            return max(seg.get("start", 0) + seg.get("duration", 0) for seg in transcript_data)
        
        return 0.0

    def _verify_with_groq(self, transcript_data: Union[Dict, List], screenshots: List[Dict], 
                          ocr_data: Optional[Union[Dict, List]], metadata: Dict) -> Optional[CoverageResult]:
        duration = self._get_video_duration(transcript_data, metadata)
        
        prompt = self._build_groq_prompt(transcript_data, screenshots, ocr_data, duration)
        
        for model in [self.primary_model, self.fallback_model]:
            try:
                response = self._call_groq_api(prompt, model)
                result = self._parse_groq_response(response, ocr_data)
                if result:
                    return result
            except Exception as e:
                print(f"Model {model} failed: {e}")
                continue
        
        return None

    def _build_groq_prompt(self, transcript_data: Union[Dict, List], screenshots: List[Dict], 
                           ocr_data: Optional[Union[Dict, List]], duration: float) -> str:
        screenshot_times = [s["timestamp"] for s in screenshots]
        
        transcript_segments = []
        if isinstance(transcript_data, list):
            for seg in transcript_data[:50]:
                start = seg.get("start", 0)
                text = seg.get("text", "")
                transcript_segments.append(f"{start:.1f}s: {text[:100]}")
        
        ocr_count = 0
        if isinstance(ocr_data, dict):
            ocr_count = len(ocr_data.get('results', []))
        elif isinstance(ocr_data, list):
            ocr_count = len(ocr_data)
            
        ocr_info = "OCR data not available" if ocr_data is None else f"OCR available with {ocr_count} entries"
        
        prompt = f"""You are a video coverage verification system. Analyze if visual information is completely captured.

VIDEO DURATION: {duration:.1f} seconds
SCREENSHOT COUNT: {len(screenshots)}
SCREENSHOT TIMESTAMPS: {screenshot_times[:30]}
OCR STATUS: {ocr_info}

TRANSCRIPT SAMPLE (first 50 segments):
{chr(10).join(transcript_segments[:50])}

TASK:
1. Identify timestamps where visual information is likely present but NOT captured
2. Consider ±5 second window for matching
3. Focus on visual cues: "see", "look", "shown", "diagram", "here", "this slide", "chart", "graph"
4. Return ONLY valid JSON, no markdown

OUTPUT FORMAT (strict JSON):
{{
  "missing_timestamps": [12.4, 88.9],
  "confidence": 0.95,
  "reasoning": "brief explanation"
}}

If coverage is complete, return empty missing_timestamps array.
Be conservative: only flag clear gaps."""

        return prompt

    def _call_groq_api(self, prompt: str, model: str) -> Dict:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a precise video coverage analyzer. Return only valid JSON."},
                {"role": "user", "content": prompt}
            ],
            "temperature": self.temperature,
            "max_tokens": 1024
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        
        return response.json()

    def _parse_groq_response(self, response: Dict, ocr_data: Optional[Dict]) -> Optional[CoverageResult]:
        try:
            content = response["choices"][0]["message"]["content"].strip()
            
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()
            
            result = json.loads(content)
            
            missing = result.get("missing_timestamps", [])
            confidence = float(result.get("confidence", 0.85))
            
            if ocr_data is None:
                confidence = max(0.0, confidence - 0.05)
            
            return CoverageResult(
                coverage_complete=len(missing) == 0,
                missing_timestamps=missing,
                confidence=confidence,
                method_used="groq",
                details={
                    "model": response.get("model", "unknown"),
                    "reasoning": result.get("reasoning", "")
                }
            )
        except Exception as e:
            print(f"Failed to parse Groq response: {e}")
            return None

    def _verify_with_heuristics(self, transcript_data: Union[Dict, List], screenshots: List[Dict], 
                                ocr_data: Optional[Union[Dict, List]], metadata: Dict) -> CoverageResult:
        duration = self._get_video_duration(transcript_data, metadata)
        missing_timestamps = []
        confidence = 0.92
        
        if ocr_data is None:
            confidence -= 0.05
        
        check_results = {
            "screenshot_density": False,
            "scene_gap": False,
            "ocr_coverage": False,
            "visual_cue_coverage": False
        }
        
        if len(screenshots) > 0:
            density = duration / len(screenshots)
            check_results["screenshot_density"] = density <= 120
        
        scene_gaps = self._check_scene_gaps(transcript_data, screenshots)
        check_results["scene_gap"] = len(scene_gaps) == 0
        missing_timestamps.extend(scene_gaps)
        
        if ocr_data is not None:
            ocr_coverage = self._check_ocr_coverage(ocr_data, screenshots)
            check_results["ocr_coverage"] = ocr_coverage >= 0.3
        else:
            check_results["ocr_coverage"] = True
        
        visual_cue_gaps = self._check_visual_cues(transcript_data, screenshots)
        check_results["visual_cue_coverage"] = len(visual_cue_gaps) == 0
        missing_timestamps.extend(visual_cue_gaps)
        
        missing_timestamps = sorted(list(set(missing_timestamps)))
        
        coverage_complete = all(check_results.values())
        
        return CoverageResult(
            coverage_complete=coverage_complete,
            missing_timestamps=missing_timestamps,
            confidence=confidence,
            method_used="heuristic",
            details=check_results
        )

    def _check_scene_gaps(self, transcript_data: Union[Dict, List], screenshots: List[Dict]) -> List[float]:
        if not isinstance(transcript_data, list) or not screenshots:
            return []
        
        gaps = []
        screenshot_times = [s["timestamp"] for s in screenshots]
        
        for i, seg in enumerate(transcript_data):
            start = seg.get("start", 0)
            duration = seg.get("duration", 0)
            
            if duration > 180:
                has_nearby = any(
                    abs(st - start) <= self.timestamp_window or 
                    abs(st - (start + duration/2)) <= self.timestamp_window or
                    abs(st - (start + duration)) <= self.timestamp_window
                    for st in screenshot_times
                )
                
                if not has_nearby:
                    gaps.append(start + duration / 2)
        
        return gaps

    def _check_ocr_coverage(self, ocr_data: Union[Dict, List], screenshots: List[Dict]) -> float:
        if not ocr_data or not screenshots:
            return 0.0
        
        results = []
        if isinstance(ocr_data, dict):
            results = ocr_data.get("results", [])
        elif isinstance(ocr_data, list):
            results = ocr_data
        if not results:
            return 0.0
        
        screenshots_with_text = sum(1 for r in results if r.get("text", "").strip())
        
        return screenshots_with_text / len(screenshots)

    def _check_visual_cues(self, transcript_data: Union[Dict, List], screenshots: List[Dict]) -> List[float]:
        if not isinstance(transcript_data, list) or not screenshots:
            return []
        
        visual_keywords = ["see", "look", "shown", "diagram", "here", "this slide", "chart", "graph", 
                          "image", "picture", "figure", "table", "display", "screen", "visual"]
        
        gaps = []
        screenshot_times = [s["timestamp"] for s in screenshots]
        
        for seg in transcript_data:
            text = seg.get("text", "").lower()
            start = seg.get("start", 0)
            
            if any(keyword in text for keyword in visual_keywords):
                has_nearby = any(abs(st - start) <= self.timestamp_window for st in screenshot_times)
                
                if not has_nearby:
                    gaps.append(start)
        
        return gaps

    def save_result(self, result: CoverageResult, output_path: Optional[str] = None) -> str:
        if output_path is None:
            output_path = self.video_path / "coverage_verification.json"
        else:
            output_path = Path(output_path)
        
        output_data = {
            "coverage_complete": result.coverage_complete,
            "missing_timestamps": result.missing_timestamps,
            "confidence": result.confidence,
            "method_used": result.method_used,
            "details": result.details,
            "video_id": self.video_id
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        return str(output_path)


def verify_video_coverage(video_id: str, base_path: str = "extracted_videos") -> CoverageResult:
    verifier = CoverageVerifier(video_id, base_path)
    result = verifier.verify_coverage()
    verifier.save_result(result)
    return result
