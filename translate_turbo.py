from deep_translator import GoogleTranslator
import re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

class TurboTranslator:
    def __init__(self):
        print("⚡ Initializing Turbo Parallel Engine...")
        self.translator = GoogleTranslator(source='hi', target='en')
        self.smart_patches = {
            "Nile": "Neeraj", "Neel": "Neeraj", "Thinker": "Laptop", 
            "Eggram": "Exams", "Conjunctions": "Questions", 
            "Theocratic": "Easy"
        }

    def clean_text(self, text):
        for wrong, correct in self.smart_patches.items():
            text = re.sub(re.escape(wrong), correct, text, flags=re.IGNORECASE)
        return text

    def translate_line(self, data):
        ts, hi_text = data
        if not hi_text.strip(): return f"{ts} "
        try:
            # Parallel request to Google
            en_text = self.translator.translate(hi_text)
            return f"{ts} {self.clean_text(en_text)}"
        except:
            return f"{ts} {hi_text}"

    def process_transcript(self, hi_path):
        hi_file = Path(hi_path)
        en_file = hi_file.parent / "transcript_en_turbo.txt"
        
        with open(hi_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # Extract timestamps and text
        tasks = []
        for line in lines:
            match = re.match(r"(\[.*?\])\s*(.*)", line.strip())
            if match: tasks.append(match.groups())

        print(f"🚀 Turbo-Translating {len(tasks)} lines in parallel...")
        
        # USE 30 PARALLEL THREADS (Maximum Speed)
        with ThreadPoolExecutor(max_workers=30) as executor:
            results = list(executor.map(self.translate_line, tasks))

        with open(en_file, "w", encoding="utf-8") as f:
            f.write("\n".join(results))
        
        print(f"✅ DONE! Saved to: {en_file.name}")

if __name__ == "__main__":
    t = TurboTranslator()
    for hi_file in Path("extracted_videos").glob("**/transcript_hi.txt"):
        t.process_transcript(hi_file)
