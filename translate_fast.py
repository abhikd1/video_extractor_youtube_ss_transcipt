from deep_translator import GoogleTranslator
import re
from pathlib import Path

class UltraFastTranslator:
    def __init__(self):
        print("⚡ Initializing Ultra-Fast Batch Engine...")
        self.translator = GoogleTranslator(source='hi', target='en')
        self.smart_patches = {
            "Nile": "Neeraj", "Thinker": "Laptop", "Eggram": "Exams",
            "Conjunctions": "Questions", "Theocratic": "Easy"
        }

    def clean_text(self, text):
        for wrong, correct in self.smart_patches.items():
            text = re.sub(re.escape(wrong), correct, text, flags=re.IGNORECASE)
        return text

    def process_transcript(self, hi_path):
        hi_file = Path(hi_path)
        en_file = hi_file.parent / "transcript_en_fast.txt"
        
        with open(hi_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        timestamps = []
        hindi_texts = []
        
        # Step 1: Parse all lines
        for line in lines:
            match = re.match(r"(\[.*?\])\s*(.*)", line.strip())
            if match:
                ts, text = match.groups()
                timestamps.append(ts)
                hindi_texts.append(text if text.strip() else "...")
        
        # Step 2: Batch Processing (50 lines at a time)
        print(f"🚀 Batch-translating {len(lines)} lines for {hi_file.parent.name}...")
        all_translated = []
        batch_size = 50
        
        for i in range(0, len(hindi_texts), batch_size):
            batch = hindi_texts[i:i + batch_size]
            # Join with a unique separator that Google won't break
            combined = " ||| ".join(batch)
            
            translated_combined = self.translator.translate(combined)
            # Split back into individual lines
            translated_batch = translated_combined.split(" ||| ")
            
            # Ensure we have the same number of lines back
            while len(translated_batch) < len(batch):
                translated_batch.append("")
                
            all_translated.extend(translated_batch[:len(batch)])
            print(f"   Done: {min(i + batch_size, len(lines))}/{len(lines)} lines", end="\r")

        # Step 3: Combine with timestamps and apply Smart Patches
        final_output = []
        for ts, text in zip(timestamps, all_translated):
            refined = self.clean_text(text.strip())
            final_output.append(f"{ts} {refined}")

        with open(en_file, "w", encoding="utf-8") as f:
            f.write("\n".join(final_output))
        
        print(f"\n✅ Finished in seconds! Saved: {en_file.name}")

if __name__ == "__main__":
    translator = UltraFastTranslator()
    for hi_file in Path("extracted_videos").glob("**/transcript_hi.txt"):
        translator.process_transcript(hi_file)
