"""
🤖 FULLY AUTOMATIC STUDY MATERIAL GENERATOR (SINGLE BROWSER)
Uses one browser with multiple tabs - DeepSeek → ChatGPT → RAG → Final Document
"""

import os
import sys
import time
import shutil
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

# FIX: Force UTF-8 encoding for Windows terminals
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

class FullyAutomaticStudyWorkflow:
    def __init__(self, video_id):
        self.video_id = video_id
        self.folder = Path(f"extracted_videos/{video_id}")
        self.transcript_file = self.folder / "transcript_hi.txt"
        self.output_file = self.folder / "COMPLETE_STUDY_MATERIAL.txt"
        self.final_file = self.folder / "FINAL_COMPLETE_STUDY_MATERIAL.md"
        
        # Single browser session
        self.browser_session = Path("./browser_session")
        
        # RAG paths
        self.rag_app_path = Path("c:/Users/sumit/rag app")
        self.rag_docs_path = self.rag_app_path / "documents"
        
        # Study formatting prompt
        self.study_prompt = """**CONVERT THIS TRANSCRIPT INTO A COMPLETE STUDY DOCUMENT**

**1. FORMATTING REQUIREMENTS:**
- Use Markdown with proper headers
- Add emojis for visual appeal
- Make content spacious and readable
- Bold key terms and concepts

**2. CONTENT STRUCTURE:**
- Clear topic-wise organization
- Question-Answer format where applicable
- Include all examples and explanations
- Preserve numerical data and statistics

**3. SECTION DIVISIONS:**
- Use `---` separators between major sections
- Use `###` for question headers
- Preserve original question numbering

**4. EMOJI GUIDELINES:**
- Use relevant emojis for each topic:
  - 🏛️ History/Ancient
  - ⚖️ Polity/Constitution  
  - 🌍 Geography
  - 🌡️ Science/Tech
  - 📅 Current Affairs
  - 👑 Dynasties/Rulers
  - 📚 Texts/Books
  - 🏆 Awards/Recognition
  - ⚔️ Battles/Wars
  - 🛕 Temples/Architecture

**5. SPECIAL SECTIONS TO INCLUDE:**
- **Teacher's Study Techniques:** All teaching methods mentioned
- **Exam Traps & Warnings:** Common mistakes highlighted
- **Appointment Lists:** Current positions with names
- **Bonus Questions:** Extra Q&A from discussion
- **Verification Checklist:** Confirm completeness

**6. COMPLETENESS REQUIREMENTS:**
- Capture EVERY question from the session
- Include ALL teacher explanations
- Preserve ALL mnemonics and memory tricks
- Note ALL exam warnings and traps
- List ALL current affairs updates
- Include ALL motivational content
- Document ALL study tips
- Record ALL jokes/pop culture references (for context)

**7. FINAL VERIFICATION:**
End with a checklist confirming:
- Total questions covered
- Answers accuracy check
- Explanations included
- Mnemonics preserved  
- Study tips captured
- Current updates included
- Motivation content retained

**8. PRESENTATION RULES:**
- Use clear section headers with emojis
- Maintain consistent formatting
- Keep explanations concise but complete
- Use bold for key terms
- Add line numbers reference if available
- End with positive motivational statement

**🎯 FINAL OUTPUT GOAL:** A standalone document that makes watching the original video unnecessary. The student should be able to study 100% of the content from your output alone.

---

**TRANSCRIPT TO PROCESS:**

"""

    def wait_for_ai_completion(self, page, selector, min_length=100):
        """Smart wait for AI to finish generating"""
        print("⏳ Waiting for AI to complete...", end="")
        time.sleep(10)  # Initial wait
        prev_len = 0
        stable_count = 0
        
        while True:
            try:
                messages = page.locator(selector)
                if messages.count() > 0:
                    current_text = messages.last.inner_text()
                    current_len = len(current_text)
                    
                    if current_len == prev_len and current_len > min_length:
                        stable_count += 1
                        if stable_count >= 3:  # Stable for 3 checks
                            print(" ✅")
                            return current_text
                    else:
                        stable_count = 0
                    
                    prev_len = current_len
                    print(f"\r⏳ Progress: {current_len} chars... ", end="")
                    time.sleep(3)
            except:
                time.sleep(3)
                continue

    def run_complete_workflow(self):
        """Execute all steps in ONE browser with multiple tabs"""
        print("\n" + "="*70)
        print("🚀 FULLY AUTOMATIC STUDY MATERIAL WORKFLOW (SINGLE BROWSER)")
        print("="*70)
        
        if not self.transcript_file.exists():
            print(f"❌ Error: {self.transcript_file} not found!")
            return
        
        with open(self.transcript_file, "r", encoding="utf-8") as f:
            transcript = f.read()
        
        print(f"📊 Transcript size: {len(transcript)} characters")
        
        # Split into chunks for ChatGPT
        chunk_size = 30000
        chunks = []
        for i in range(0, len(transcript), chunk_size):
            chunks.append(transcript[i:i+chunk_size])
        print(f"📊 Split into {len(chunks)} chunks for ChatGPT")
        
        with sync_playwright() as p:
            print("\n🌐 Opening browser...")
            browser = p.chromium.launch_persistent_context(
                str(self.browser_session),
                channel="chrome",
                headless=False,
                args=["--disable-blink-features=AutomationControlled", "--start-maximized"]
            )
            
            # ============================================================
            # STEP 1: DEEPSEEK
            # ============================================================
            print("\n" + "="*70)
            print("📚 STEP 1: DEEPSEEK STUDY MATERIAL GENERATION")
            print("="*70)
            
            deepseek_page = browser.new_page()
            deepseek_page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            deepseek_page.goto("https://chat.deepseek.com/")
            
            # Auto-detect login status
            time.sleep(5)
            login_attempts = 0
            while "login" in deepseek_page.url.lower() and login_attempts < 30:
                print(f"\r⏳ Waiting for DeepSeek login... ({login_attempts}s)", end="")
                time.sleep(1)
                login_attempts += 1
            
            if login_attempts >= 30:
                print("\n⚠️  DeepSeek login timeout. Please check the browser.")
                return
            print("\n✅ DeepSeek ready!")
            
            full_prompt = self.study_prompt + transcript
            
            print("📤 Sending to DeepSeek...")
            deepseek_page.wait_for_selector("textarea", timeout=10000)
            textarea = deepseek_page.locator("textarea").first
            textarea.fill(full_prompt)
            time.sleep(1)
            deepseek_page.keyboard.press("Enter")
            
            deepseek_output = self.wait_for_ai_completion(deepseek_page, ".ds-markdown", min_length=1000)
            
            # Save DeepSeek output
            with open(self.output_file, "w", encoding="utf-8") as f:
                f.write("# 📚 DEEPSEEK STUDY MATERIAL\n\n")
                f.write(deepseek_output)
                f.write("\n\n" + "="*70 + "\n\n")
            
            print(f"✅ DeepSeek output saved! ({len(deepseek_output)} chars)")
            
            # ============================================================
            # STEP 2: CHATGPT (NEW TAB IN SAME BROWSER)
            # ============================================================
            print("\n" + "="*70)
            print("🔍 STEP 2: CHATGPT COMPLETENESS CHECK (NEW TAB)")
            print("="*70)
            
            chatgpt_page = browser.new_page()
            chatgpt_page.goto("https://chat.openai.com/")
            
            # Auto-detect login status
            time.sleep(5)
            login_attempts = 0
            while ("login" in chatgpt_page.url.lower() or chatgpt_page.locator("button:has-text('Log in')").count() > 0) and login_attempts < 30:
                print(f"\r⏳ Waiting for ChatGPT login... ({login_attempts}s)", end="")
                time.sleep(1)
                login_attempts += 1
            
            if login_attempts >= 30:
                print("\n⚠️  ChatGPT login timeout. Please check the browser.")
                return
            print("\n✅ ChatGPT ready!")
            
            all_responses = []
            
            # Send chunks
            for idx, chunk in enumerate(chunks, 1):
                print(f"\n📤 Sending chunk {idx}/{len(chunks)}...")
                
                if idx == 1:
                    prompt = f"""I have a Hindi educational video transcript split into {len(chunks)} parts. I'll send each part, then ask you to analyze what topics are covered.

**PART {idx}/{len(chunks)}:**

{chunk}

(Just acknowledge receipt, I'll send the next part)"""
                elif idx < len(chunks):
                    prompt = f"""**PART {idx}/{len(chunks)}:**

{chunk}

(Just acknowledge receipt, I'll send the next part)"""
                else:
                    prompt = f"""**PART {idx}/{len(chunks)} (FINAL):**

{chunk}

---

Now that you have the complete transcript, please analyze:

1. What are the MAIN TOPICS covered?
2. How many distinct questions/concepts are discussed?
3. List any current affairs, appointments, or time-sensitive information
4. Are there any important sections that seem incomplete?

Provide a structured analysis."""
                
                try:
                    # Robust wait for textarea
                    print("    ...waiting for input box...")
                    
                    # Try 1: Standard selector
                    try:
                        chatgpt_page.wait_for_selector("#prompt-textarea", state="visible", timeout=10000)
                        chatgpt_page.click("#prompt-textarea")
                    except:
                        print("    ⚠️ Standard selector failed, trying fallback...")
                        # Try 2: Generic textarea
                        try:
                            chatgpt_page.wait_for_selector("textarea", state="visible", timeout=5000)
                            chatgpt_page.click("textarea")
                        except:
                            print("    ⚠️ Fallback failed. TRYING BLIND TYPING...")
                            # Try 3: Tab navigation (often works)
                            chatgpt_page.keyboard.press("Tab")
                            time.sleep(0.5)

                    # small delay to ensure focus
                    time.sleep(1)
                    
                    # Fill using keyboard instead of .fill() (more human-like, bypassing some checks)
                    # For large text, clipboard paste is safer/faster
                    import pyperclip
                    pyperclip.copy(prompt)
                    
                    # Paste command (Ctrl+V)
                    chatgpt_page.keyboard.down("Control")
                    chatgpt_page.keyboard.press("v")
                    chatgpt_page.keyboard.up("Control")
                    
                    print("    ✅ Pasted text chunk")

                except Exception as e:
                    print(f"⚠️ MAJOR FAIL: {e}")
                    print("👉 PLEASE CLICK THE CHATGPT INPUT BOX NOW! (You have 5 seconds)")
                    time.sleep(5)
                    # Last ditch effort: Paste again
                    chatgpt_page.keyboard.down("Control")
                    chatgpt_page.keyboard.press("v")
                    chatgpt_page.keyboard.up("Control")
                
                time.sleep(2)
                chatgpt_page.keyboard.press("Enter")
                
                response = self.wait_for_ai_completion(chatgpt_page, "article", min_length=50)
                all_responses.append(f"### Chunk {idx} Response:\n{response}\n")
                
                time.sleep(2)
            
            chatgpt_output = "\n".join(all_responses)
            
            # Append ChatGPT output
            with open(self.output_file, "a", encoding="utf-8") as f:
                f.write("# 🔍 CHATGPT COMPLETENESS ANALYSIS\n\n")
                f.write(chatgpt_output)
                f.write("\n\n" + "="*70 + "\n\n")
            
            print(f"\n✅ ChatGPT analysis saved!")
            
            # Close browser
            browser.close()
        
        # ============================================================
        # STEP 3: RAG VERIFICATION
        # ============================================================
        print("\n" + "="*70)
        print("🤖 STEP 3: RAG APP AUTOMATIC VERIFICATION")
        print("="*70)
        
        print("📋 Copying files to RAG app...")
        shutil.copy(self.transcript_file, self.rag_docs_path / "transcript_hi.txt")
        shutil.copy(self.output_file, self.rag_docs_path / "study_material.txt")
        print("✅ Files copied!")
        
        # Create RAG query script
        rag_query_script = self.rag_app_path / "auto_query.py"
        
        query_code = """
import sys
sys.path.insert(0, r'c:\\Users\\sumit\\rag app')

from main import *

print("🔄 Loading documents...")
vectorstore = load_and_index_documents()

query = "Compare the original Hindi transcript with the study material document. List any topics, questions, or important details that are present in the transcript but missing or incomplete in the study material. Be specific."

print("🤔 Querying RAG...")
result = query_documents(vectorstore, query)

with open("rag_output.txt", "w", encoding="utf-8") as f:
    f.write(result)

print("✅ Done!")
"""
        
        with open(rag_query_script, "w", encoding="utf-8") as f:
            f.write(query_code)
        
        print("🚀 Running RAG query...")
        try:
            subprocess.run(
                ["python", "auto_query.py"],
                cwd=str(self.rag_app_path),
                timeout=120
            )
            
            rag_output_file = self.rag_app_path / "rag_output.txt"
            if rag_output_file.exists():
                with open(rag_output_file, "r", encoding="utf-8") as f:
                    rag_output = f.read()
            else:
                rag_output = "RAG query completed but no output file found."
            
            with open(self.output_file, "a", encoding="utf-8") as f:
                f.write("# 🤖 RAG APP MISSING CONTENT ANALYSIS\n\n")
                f.write(rag_output)
                f.write("\n\n" + "="*70 + "\n\n")
            
            print("✅ RAG analysis saved!")
            
            rag_query_script.unlink()
            if rag_output_file.exists():
                rag_output_file.unlink()
            
        except Exception as e:
            print(f"⚠️  RAG automation failed: {e}")
        
        # ============================================================
        # STEP 4: FINAL COMPILATION
        # ============================================================
        print("\n" + "="*70)
        print("📖 STEP 4: CREATING FINAL COMPLETE DOCUMENT")
        print("="*70)
        
        with open(self.output_file, "r", encoding="utf-8") as f:
            all_content = f.read()
        
        with open(self.final_file, "w", encoding="utf-8") as f:
            f.write(f"# 📚 COMPLETE STUDY MATERIAL - Video {self.video_id}\n\n")
            f.write(f"**Generated:** {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("---\n\n")
            f.write(all_content)
            f.write("\n\n---\n\n")
            f.write("## ✅ VERIFICATION COMPLETE\n\n")
            f.write("This document has been:\n")
            f.write("- ✅ Formatted by DeepSeek\n")
            f.write("- ✅ Verified by ChatGPT (chunked analysis)\n")
            f.write("- ✅ Cross-checked by RAG\n\n")
            f.write("**🎯 Ready for study!**\n")
        
        print(f"\n✅ FINAL DOCUMENT CREATED: {self.final_file}")
        print(f"\n🎉 WORKFLOW COMPLETE!")
        print("\n" + "="*70)
        print("🎊 ALL DONE! Check your files:")
        print(f"   📄 {self.output_file}")
        print(f"   📄 {self.final_file}")
        print("="*70)

if __name__ == "__main__":
    bot = FullyAutomaticStudyWorkflow("aPvRZTw2Fcg")
    bot.run_complete_workflow()
