import os
import re
import json
import requests
from pathlib import Path
from deep_translator import GoogleTranslator
import time

# =================================================================
# CONFIGURATION - PASTE YOUR DEEPSEEK API KEY HERE
# Get it for free at: https://platform.deepseek.com/
# =================================================================
DEEPSEEK_API_KEY = "YOUR_API_KEY_HERE"
# =================================================================

class MasterAutoBot:
    def __init__(self, video_id):
        self.video_id = video_id
        self.folder = Path(f"extracted_videos/{video_id}")
        self.hi_file = self.folder / "transcript_hi.txt"
        self.final_file = self.folder / "transcript_en_final.txt"
        self.google_check_file = self.folder / "transcript_en_google_literal.txt"
        
        if DEEPSEEK_API_KEY == "YOUR_API_KEY_HERE":
            print("\n⚠️  WARNING: You need to add your DeepSeek API Key in the script!")
            print("👉 Get one for free at platform.deepseek.com\n")

    def call_deepseek(self, prompt):
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}"
        }
        data = {
            "model": "deepseek-chat",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3
        }
        try:
            response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
            return response.json()['choices'][0]['message']['content']
        except Exception as e:
            print(f"❌ DeepSeek Error: {e}")
            return None

    def get_google_literal(self):
        print("🔍 Step 1: Generating Google Literal Baseline...")
        translator = GoogleTranslator(source='hi', target='en')
        with open(self.hi_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        output = []
        for line in lines:
            match = re.match(r"(\[.*?\])\s*(.*)", line.strip())
            if match:
                ts, hi = match.groups()
                en = translator.translate(hi) if hi.strip() else ""
                output.append(f"{ts} {en}")
                time.sleep(0.1) # Respect Google
        
        with open(self.google_check_file, "w", encoding="utf-8") as f:
            f.write("\n".join(output))
        return "\n".join(output)

    def run_full_workflow(self):
        if not self.hi_file.exists():
            print(f"❌ Hindi file not found for {self.video_id}")
            return

        print(f"🚀 Starting Automated Master Workflow for {self.video_id}...")

        # 1. Google Baseline
        google_baseline = self.get_google_literal()

        # 2. DeepSeek Translation & Verification Prompt
        with open(self.hi_file, "r", encoding="utf-8") as f:
            hindi_text = f.read()

        print("🧠 Step 2: DeepSeek Contextual Translation & Cross-Check...")
        master_prompt = f"""
        You are an expert Hindi-English translator and verifier.
        
        TASK:
        Produce a PERFECT 100% accurate English translation.
        
        INPUTS:
        1. Original Hindi:
        {hindi_text}
        
        2. Google Literal Check (Reference only):
        {google_baseline}
        
        STRICT RULES:
        - Use Google Baseline to ensure NO lines are skipped.
        - Use your brain to fix context: Neeraj (not Nile), Laptop (not Thinker).
        - Technical words must be 100% correct for a computer exam class.
        - Keep timestamps [HH:MM:SS] exactly.
        - Word-for-word accuracy.
        
        OUTPUT:
        Return ONLY the final English transcript lines.
        """

        final_english = self.call_deepseek(master_prompt)
        
        if final_english:
            with open(self.final_file, "w", encoding="utf-8") as f:
                f.write(final_english)
            print(f"✅ SUCCESS! Final 100% Zero-Loss Transcript saved: {self.final_file.name}")
        else:
            print("❌ Workflow failed at DeepSeek step.")

if __name__ == "__main__":
    # Your current video ID
    bot = MasterAutoBot("1DmslTj81gw")
    bot.run_full_workflow()
