import os
import re
from pathlib import Path
from transformers import MarianMTModel, MarianTokenizer

class AITranslator:
    def __init__(self):
        print("🤖 Loading AI Translation Model (Hindi -> English)...")
        self.model_name = "Helsinki-NLP/opus-mt-hi-en"
        self.tokenizer = MarianTokenizer.from_pretrained(self.model_name)
        self.model = MarianMTModel.from_pretrained(self.model_name)
        print("✅ Model Loaded Successfully!")

    def translate_line(self, line):
        # Regex to separate timestamp and text: [00:00:00] Text
        match = re.match(r"(\[.*?\])\s*(.*)", line)
        if not match:
            return line

        timestamp, hindi_text = match.groups()
        
        if not hindi_text.strip():
            return f"{timestamp} "

        # AI Translation logic
        inputs = self.tokenizer(hindi_text, return_tensors="pt", padding=True)
        translated_tokens = self.model.generate(**inputs)
        english_text = self.tokenizer.decode(translated_tokens[0], skip_special_tokens=True)

        return f"{timestamp} {english_text}"

    def process_folder(self, folder_path):
        folder = Path(folder_path)
        hi_file = folder / "transcript_hi.txt"
        en_file = folder / "transcript_en_ai.txt"

        if not hi_file.exists():
            print(f"⚠️ No Hindi transcript found in {folder.name}")
            return

        print(f"📄 Translating: {hi_file.name} in {folder.name}...")
        
        with open(hi_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        translated_lines = []
        total = len(lines)
        
        for i, line in enumerate(lines):
            translated_lines.append(self.translate_line(line.strip()))
            if (i + 1) % 10 == 0:
                print(f"   Progress: {i+1}/{total} segments translated...")

        with open(en_file, "w", encoding="utf-8") as f:
            f.write("\n".join(translated_lines))
        
        print(f"✅ Saved: {en_file.name}")

def main():
    translator = AITranslator()
    
    # Path to your extracted_videos folder
    base_dir = Path("extracted_videos")
    
    if not base_dir.exists():
        print("❌ 'extracted_videos' directory not found!")
        return

    # Process all subfolders
    video_folders = [d for d in base_dir.iterdir() if d.is_dir()]
    
    if not video_folders:
        print("❌ No video folders found to translate.")
        return

    for folder in video_folders:
        translator.process_folder(folder)

if __name__ == "__main__":
    main()
