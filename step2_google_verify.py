from deep_translator import GoogleTranslator
import re
from pathlib import Path
import time

class GoogleLiteralChecker:
    def __init__(self):
        print("🔍 Initializing Google Literal Verification Engine...")
        self.translator = GoogleTranslator(source='hi', target='en')

    def process_transcript(self, hi_path):
        hi_file = Path(hi_path)
        en_file = hi_file.parent / "transcript_en_google_literal.txt"
        
        with open(hi_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        output = []
        total = len(lines)
        
        print(f"🎬 Creating literal baseline for: {hi_file.parent.name}")
        
        for i, line in enumerate(lines):
            match = re.match(r"(\[.*?\])\s*(.*)", line.strip())
            if match:
                ts, hi = match.groups()
                # We want a direct, literal translation for verification
                try:
                    en = self.translator.translate(hi) if hi.strip() else ""
                except:
                    en = "[ERROR]"
                output.append(f"{ts} {en}")
            
            # Progress update
            if (i+1) % 10 == 0 or (i+1) == total:
                print(f"   Verification Progress: {i+1}/{total}...", end='\r')
            
            # Human-like delay to prevent Google blocking and ensure line integrity
            time.sleep(0.3) 

        with open(en_file, "w", encoding="utf-8") as f:
            f.write("\n".join(output))
        
        print(f"\n✅ Literal baseline created: {en_file.name}")

if __name__ == "__main__":
    checker = GoogleLiteralChecker()
    # Target our specific video
    hi_file = Path("extracted_videos/1DmslTj81gw/transcript_hi.txt")
    if hi_file.exists():
        checker.process_transcript(hi_file)
