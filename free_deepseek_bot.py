import os
import time
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

class StealthDeepSeekBot:
    def __init__(self, video_id):
        self.video_id = video_id
        self.folder = Path(f"extracted_videos/{video_id}")
        self.hi_file = self.folder / "transcript_hi.txt"
        self.output_file = self.folder / "transcript_en_deepseek.txt"
        self.user_data_dir = Path("./browser_session")

    def run_automation(self):
        if not self.hi_file.exists():
            print(f"❌ Error: {self.hi_file} not found!")
            return

        with open(self.hi_file, "r", encoding="utf-8") as f:
            hindi_text = f.read()

        with sync_playwright() as p:
            print("🌐 Opening Real Chrome (Stealth Mode)...")
            # We use the real Chrome binary on your system to bypass Google's block
            browser = p.chromium.launch_persistent_context(
                str(self.user_data_dir),
                channel="chrome", # USES YOUR ACTUAL CHROME
                headless=False,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--start-maximized"
                ]
            )
            page = browser.new_page()
            
            # Mask the automation flag even more
            page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            page.goto("https://chat.deepseek.com/")

            print("\n" + "="*50)
            print("🔐 STEP 1: PLEASE LOG IN MANUALLY.")
            print("💡 TIP: Try logging in with EMAIL/PASSWORD or PHONE instead of Google.")
            print("🔐 STEP 2: ONCE YOU ARE LOGGED IN...")
            print("👉 PRESS [ENTER] IN THIS TERMINAL TO START TRANSLATION")
            print("="*50)
            
            input("\nPress Enter once you are ready...")

            print("🚀 Preparing the Mega-Prompt...")
            prompt = f"Translate this Hindi transcript to English WORD-FOR-WORD. Keep timestamps [HH:MM:SS]. Fix names like Neeraj. Technical terms must be accurate.\n\nHindi Transcript:\n{hindi_text}"
            
            page.wait_for_selector("textarea", timeout=10000)
            textarea = page.locator("textarea").first
            textarea.fill(prompt)
            time.sleep(1)
            page.keyboard.press("Enter")

            print("⌨️ DeepSeek is thinking... Please wait.")
            
            time.sleep(15) 
            prev_len = 0
            while True:
                messages = page.locator(".ds-markdown")
                if messages.count() > 0:
                    current_text = messages.last.inner_text()
                    if len(current_text) == prev_len and len(current_text) > 100:
                        break
                    prev_len = len(current_text)
                    print(f"📊 Progress: {len(current_text)} characters received...", end="\r")
                time.sleep(5)

            with open(self.output_file, "w", encoding="utf-8") as f:
                f.write(messages.last.inner_text())

            print(f"\n✅ SUCCESS! File saved: {self.output_file.name}")
            input("Press Enter to finish and exit...")
            browser.close()

if __name__ == "__main__":
    bot = StealthDeepSeekBot("1DmslTj81gw")
    bot.run_automation()
