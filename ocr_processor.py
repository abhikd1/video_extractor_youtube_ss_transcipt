import pytesseract
from PIL import Image
from pathlib import Path

def run_ocr(slides_dir: Path):
    out = slides_dir / "ocr_text.txt"

    # Note: Requires Tesseract-OCR installed on the system path
    try:
        with open(out, "w", encoding="utf-8") as f:
            for img in sorted(slides_dir.glob("*.png")):
                text = pytesseract.image_to_string(Image.open(img))
                f.write(f"\n--- {img.name} ---\n{text}\n")
        print("📝 OCR complete")
    except Exception as e:
        print(f"❌ OCR failed: {e}. Ensure Tesseract-OCR is installed.")

if __name__ == "__main__":
    # Test if called directly
    pass
