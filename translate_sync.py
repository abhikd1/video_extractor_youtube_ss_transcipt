from deep_translator import GoogleTranslator
import re
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor

class SyncStreamTranslator:
    def __init__(self):
        print("🚀 Initializing Sync-Stream Engine...")
        self.translator = GoogleTranslator(source='hi', target='en')
        # Technical Fix Dictionary
        self.smart_patches = {
            "Nile": "Neeraj", "Neel": "Neeraj", "Thinker": "Laptop", 
            "Eggram": "Exams", "Conjunctions": "Questions", 
            "Theocratic": "Easy", "Inkt": "Ink"
        }

    def clean_text(self, text):
        for wrong, correct in self.smart_patches.items():
            text = re.sub(re.escape(wrong), correct, text, flags=re.IGNORECASE)
        return text

    def translate_single_line(self, line_data):
        ts, hindi_text = line_data
        if not hindi_text.strip():
            return f"{ts} "
        
        try:
            # Phase 1: High Accuracy Translation
            translated = self.translator.translate(hindi_text)
            # Phase 2: Apply context fixes
            refined = self.clean_text(translated)
            return f"{ts} {refined}"
        except:
            return f"{ts} {hindi_text}"

    def process_transcript(self, hi_path):
        hi_file = Path(hi_path)
        en_file = hi_file.parent / "transcript_en_final.txt"
        
        with open(hi_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # Parse data
        to_process = []
        for line in lines:
            match = re.match(r"(\[.*?\])\s*(.*)", line.strip())
            if match:
                to_process.append(match.groups())

        print(f"🎬 Translating {len(to_process)} lines for {hi_file.parent.name}...")
        
        # USE MULTI-THREADING FOR SPEED (10 lines at a time)
        # This is fast but keeps the lines SEPARATE.
        with ThreadPoolExecutor(max_workers=5) as executor:
            results = list(executor.map(self.translate_single_line, to_process))

        with open(en_file, "w", encoding="utf-8") as f:
            f.write("\n".join(results))
        
        print(f"\n✅ 100% STRUCTURE PRESERVED! Saved: {en_file.name}")

if __name__ == "__main__":
    translator = SyncStreamTranslator()
    for hi_file in Path("extracted_videos").glob("**/transcript_hi.txt"):
        translator.process_transcript(hi_file)
