from deep_translator import GoogleTranslator
import os
import re
from pathlib import Path
import time

class PerfectTranslator:
    def __init__(self):
        print("🚀 Initializing High-Accuracy Google Translate Engine...")
        self.translator = GoogleTranslator(source='hi', target='en')

    def translate_text(self, text):
        if not text.strip():
            return ""
        try:
            # Google Translate is much better at names like "Neeraj" than local AI
            return self.translator.translate(text)
        except Exception as e:
            print(f"⚠️ Error translating segment: {e}")
            return text

    def process_transcript(self, hi_file_path):
        hi_file = Path(hi_file_path)
        en_file = hi_file.parent / "transcript_en_perfect.txt"
        
        print(f"📄 Processing: {hi_file}")
        
        with open(hi_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        translated_output = []
        total = len(lines)
        
        for i, line in enumerate(lines):
            # Extract timestamp and text
            match = re.match(r"(\[.*?\])\s*(.*)", line.strip())
            if match:
                ts, hindi_text = match.groups()
                english_text = self.translate_text(hindi_text)
                translated_output.append(f"{ts} {english_text}")
            else:
                translated_output.append(line.strip())
            
            # Show progress
            if (i+1) % 10 == 0 or (i+1) == total:
                print(f"   Progress: {i+1}/{total} lines done...", end='\r')
                # Slight sleep to avoid being blocked by Google (important for 470 lines)
                time.sleep(0.1)

        with open(en_file, "w", encoding="utf-8") as f:
            f.write("\n".join(translated_output))
        
        print(f"\n✅ 100% Completed! Saved to: {en_file.name}")

def main():
    service = PerfectTranslator()
    
    # Auto-find all hi transcripts
    base_dir = Path("extracted_videos")
    hi_files = list(base_dir.glob("**/transcript_hi.txt"))
    
    if not hi_files:
        print("❌ No transcript_hi.txt files found!")
        return

    for hi_file in hi_files:
        service.process_transcript(hi_file)

if __name__ == "__main__":
    main()
