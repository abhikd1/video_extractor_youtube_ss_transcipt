"""
OCR TEXT EXTRACTION FROM VIDEO SCREENSHOTS
Extracts all visible text from images using multiple OCR engines
"""

import os
import json
from pathlib import Path
from PIL import Image
import sys

# Force UTF-8 encoding for Windows terminals to support emojis
if sys.platform == "win32":
    try:
        import codecs
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

# Try multiple OCR engines (fallback chain)
OCR_ENGINE = None

# Try PaddleOCR (best accuracy)
try:
    from paddleocr import PaddleOCR
    OCR_ENGINE = "paddleocr"
    print("✅ Using PaddleOCR (high accuracy)")
except ImportError:
    pass

# Fallback to pytesseract
if OCR_ENGINE is None:
    try:
        import pytesseract
        OCR_ENGINE = "tesseract"
        print("✅ Using Tesseract OCR")
    except ImportError:
        pass

# Fallback to easyocr
if OCR_ENGINE is None:
    try:
        import easyocr
        OCR_ENGINE = "easyocr"
        print("✅ Using EasyOCR")
    except ImportError:
        pass

if OCR_ENGINE is None:
    print("⚠️  No OCR engine found. Install one:")
    print("   pip install paddleocr")
    print("   OR pip install pytesseract")
    print("   OR pip install easyocr")


class OCRProcessor:
    """Extract text from screenshots with multiple OCR engine support"""
    
    def __init__(self, engine=None):
        self.engine = engine or OCR_ENGINE
        self.ocr = None
        
        if self.engine == "paddleocr":
            self.ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
        elif self.engine == "easyocr":
            self.ocr = easyocr.Reader(['en'])
        elif self.engine == "tesseract":
            # Check if tesseract is installed
            try:
                pytesseract.get_tesseract_version()
            except:
                print("⚠️  Tesseract not found. Install from: https://github.com/tesseract-ocr/tesseract")
                self.engine = None
    
    def extract_text_from_image(self, image_path):
        """Extract text from a single image"""
        if self.engine is None:
            return {"error": "No OCR engine available"}
        
        try:
            if self.engine == "paddleocr":
                result = self.ocr.ocr(str(image_path), cls=True)
                if result and result[0]:
                    text_lines = [line[1][0] for line in result[0]]
                    confidence_scores = [line[1][1] for line in result[0]]
                    return {
                        "text": "\n".join(text_lines),
                        "lines": text_lines,
                        "confidence": sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
                    }
                return {"text": "", "lines": [], "confidence": 0}
            
            elif self.engine == "easyocr":
                result = self.ocr.readtext(str(image_path))
                text_lines = [item[1] for item in result]
                confidence_scores = [item[2] for item in result]
                return {
                    "text": "\n".join(text_lines),
                    "lines": text_lines,
                    "confidence": sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
                }
            
            elif self.engine == "tesseract":
                img = Image.open(image_path)
                text = pytesseract.image_to_string(img)
                return {
                    "text": text.strip(),
                    "lines": [line for line in text.split('\n') if line.strip()],
                    "confidence": 0.85  # Tesseract doesn't provide confidence easily
                }
        
        except Exception as e:
            return {"error": str(e)}
    
    def process_directory(self, screenshots_dir, output_file=None):
        """Process all images in a directory"""
        screenshots_dir = Path(screenshots_dir)
        
        if not screenshots_dir.exists():
            print(f"❌ Directory not found: {screenshots_dir}")
            return None
        
        image_files = sorted(screenshots_dir.glob("*.jpg")) + sorted(screenshots_dir.glob("*.png"))
        
        if not image_files:
            print(f"❌ No images found in {screenshots_dir}")
            return None
        
        print(f"🔍 Processing {len(image_files)} images with {self.engine}...")
        
        results = []
        
        for i, img_file in enumerate(image_files, 1):
            print(f"   [{i}/{len(image_files)}] {img_file.name}...", end=" ")
            
            ocr_result = self.extract_text_from_image(img_file)
            
            result_entry = {
                "filename": img_file.name,
                "path": str(img_file),
                "ocr_result": ocr_result
            }
            
            results.append(result_entry)
            
            if "error" in ocr_result:
                print(f"❌ {ocr_result['error']}")
            else:
                text_preview = ocr_result['text'][:50].replace('\n', ' ')
                print(f"✅ {len(ocr_result['text'])} chars ({text_preview}...)")
        
        # Save results
        if output_file is None:
            output_file = screenshots_dir.parent / "ocr_results.json"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        # Save text-only version
        text_output = screenshots_dir.parent / "ocr_text.txt"
        with open(text_output, 'w', encoding='utf-8') as f:
            for result in results:
                f.write(f"\n{'='*60}\n")
                f.write(f"FILE: {result['filename']}\n")
                f.write(f"{'='*60}\n")
                if 'error' not in result['ocr_result']:
                    f.write(result['ocr_result']['text'])
                    f.write("\n")
        
        print(f"\n✅ OCR complete!")
        print(f"   JSON: {output_file}")
        print(f"   Text: {text_output}")
        
        return results


def process_video_screenshots(video_id, base_dir="extracted_videos"):
    """Process screenshots for a specific video"""
    video_dir = Path(base_dir) / video_id
    screenshots_dir = video_dir / "screenshots"
    
    if not screenshots_dir.exists():
        print(f"❌ Screenshots directory not found: {screenshots_dir}")
        print("   Run extract_all.py first to extract frames.")
        return None
    
    processor = OCRProcessor()
    return processor.process_directory(screenshots_dir)


if __name__ == "__main__":
    import sys
    
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║              OCR TEXT EXTRACTION TOOL                     ║
    ║                                                           ║
    ║  Extracts all visible text from video screenshots        ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    if len(sys.argv) > 1:
        # Process specific directory
        screenshots_dir = sys.argv[1]
        processor = OCRProcessor()
        processor.process_directory(screenshots_dir)
    else:
        print("USAGE:")
        print("  python ocr_processor.py <screenshots_directory>")
        print("\nEXAMPLE:")
        print('  python ocr_processor.py "extracted_videos/VIDEO_ID/screenshots"')
        print("\nOr process all extracted videos:")
        
        # Process all extracted videos
        base_dir = Path("extracted_videos")
        if base_dir.exists():
            video_dirs = [d for d in base_dir.iterdir() if d.is_dir()]
            
            if video_dirs:
                print(f"\nFound {len(video_dirs)} extracted videos:")
                for i, vdir in enumerate(video_dirs, 1):
                    print(f"  {i}. {vdir.name}")
                
                choice = input("\nProcess all? (y/n): ")
                if choice.lower() == 'y':
                    for vdir in video_dirs:
                        print(f"\n{'='*60}")
                        print(f"Processing: {vdir.name}")
                        print(f"{'='*60}")
                        process_video_screenshots(vdir.name)
