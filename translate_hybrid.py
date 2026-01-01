from deep_translator import GoogleTranslator
import re
from pathlib import Path
import time

class HybridTranslator:
    def __init__(self):
        print("🚀 Initializing Hybrid Translation Engine...")
        self.translator = GoogleTranslator(source='hi', target='en')
        
        # 🛡️ THE "DEEPSEEK" PATCH DICTIONARY
        # Add any names or technical words here that Google gets wrong.
        self.smart_patches = {
            "Nile": "Neeraj",
            "Nile Sir": "Neeraj Sir",
            "Thinker": "Laptop",
            "Theocratic Language": "Easy Language",
            "Conjunctions": "Questions",
            "Astronomers": "Laptop Monitor",
            "Eggram": "Exams",
            "Ps2": "PS/2",
            "Kleopper": "Clear",
            "Reneum": "Rename",
            "Inkjet": "Inkjet"
        }

    def clean_text(self, text):
        # This function acts like a "Mini-DeepSeek" to fix specific errors
        for wrong, correct in self.smart_patches.items():
            # Use regex for case-insensitive replacement
            text = re.sub(re.escape(wrong), correct, text, flags=re.IGNORECASE)
        return text

    def translate_segment(self, hindi_text):
        if not hindi_text.strip():
            return ""
        try:
            # Phase 1: Google High-Speed Translation
            raw_english = self.translator.translate(hindi_text)
            
            # Phase 2: Apply Smart Patches (LLM-style corrections)
            refined_english = self.clean_text(raw_english)
            
            return refined_english
        except Exception as e:
            print(f"\n⚠️ Warning: {e}")
            return hindi_text

    def process_transcript(self, hi_path):
        hi_file = Path(hi_path)
        en_file = hi_file.parent / "transcript_en_hybrid.txt"
        
        print(f"📄 Processing: {hi_file.parent.name}")
        
        with open(hi_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        output = []
        total = len(lines)
        
        for i, line in enumerate(lines):
            match = re.match(r"(\[.*?\])\s*(.*)", line.strip())
            if match:
                ts, hindi = match.groups()
                english = self.translate_segment(hindi)
                output.append(f"{ts} {english}")
            else:
                output.append(line.strip())
            
            print(f"   Progress: {i+1}/{total} segments...", end='\r')
            time.sleep(0.05) # Prevent Google rate-limiting

        with open(en_file, "w", encoding="utf-8") as f:
            f.write("\n".join(output))
        
        print(f"\n✅ SUCCESS! Perfect Hybrid transcript saved to: {en_file.name}")

if __name__ == "__main__":
    translator = HybridTranslator()
    
    # Process all video folders
    base_dir = Path("extracted_videos")
    for hi_file in base_dir.glob("**/transcript_hi.txt"):
        translator.process_transcript(hi_file)
