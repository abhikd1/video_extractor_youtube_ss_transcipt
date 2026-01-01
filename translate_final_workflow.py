from deep_translator import GoogleTranslator
import re
from pathlib import Path

class TranslationWorkflow:
    def __init__(self, folder_path):
        self.folder = Path(folder_path)
        self.hi_file = self.folder / "transcript_hi.txt"
        self.prompt_file = self.folder / "DEEPSEEK_MEGA_PROMPT.txt"
        self.google_file = self.folder / "transcript_en_google_baseline.txt"

    def create_deepseek_prompt(self):
        if not self.hi_file.exists():
            print(f"❌ Error: {self.hi_file} not found!")
            return

        with open(self.hi_file, "r", encoding="utf-8") as f:
            hindi_content = f.read()

        prompt = f"""You are an expert professional Hindi → English translator.

TASK:
Translate the following Hindi transcript into English.

STRICT RULES (DO NOT BREAK):
1. Translate EVERY single line – do not skip anything
2. Keep ALL timestamps exactly as they are [HH:MM:SS]
3. Do NOT summarize
4. Do NOT explain
5. Do NOT add headings or bullet points
6. Do NOT remove repetitions
7. Keep the same line order
8. Technical words must be correct (Laptop, QWERTY, Input/Output, etc.)
9. Proper names must stay as names (e.g., नीरज = Neeraj, not Nile)
10. This is a WORD-FOR-WORD TRANSLATION, not a rewrite

OUTPUT FORMAT:
[HH:MM:SS] English translation

Hindi Transcript:
<<<
{hindi_content}
>>>
"""
        with open(self.prompt_file, "w", encoding="utf-8") as f:
            f.write(prompt)
        
        print(f"✅ Created Mega-Prompt for DeepSeek: {self.prompt_file}")

    def run_google_baseline(self):
        print("⚡ Running Google Translate Baseline (for quick verification)...")
        translator = GoogleTranslator(source='hi', target='en')
        
        with open(self.hi_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        output = []
        for line in lines:
            match = re.match(r"(\[.*?\])\s*(.*)", line.strip())
            if match:
                ts, hi = match.groups()
                # Simple pass, we'll use DeepSeek for the 100% accuracy
                en = translator.translate(hi) if hi.strip() else ""
                output.append(f"{ts} {en}")
        
        with open(self.google_file, "w", encoding="utf-8") as f:
            f.write("\n".join(output))
        print(f"✅ Created Google Baseline: {self.google_file}")

def main():
    # Target our specific video folder
    video_folder = "extracted_videos/1DmslTj81gw"
    wf = TranslationWorkflow(video_folder)
    
    wf.create_deepseek_prompt()
    wf.run_google_baseline()
    
    print("\n" + "="*50)
    print("🎯 NEXT STEPS FOR 100% ACCURACY:")
    print(f"1. Open this file: {wf.prompt_file}")
    print("2. Copy all text.")
    print("3. Paste into https://chat.deepseek.com")
    print("4. Save DeepSeek's reply as 'transcript_en_perfect.txt'")
    print("="*50)

if __name__ == "__main__":
    main()
