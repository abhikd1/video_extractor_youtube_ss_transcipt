# 🎯 MASTER TRANSLATION WORKFLOW (GOLD STANDARD)

> "DeepSeek does translation and verification; Google is used only as a reference, never as the final authority."

---

## 📑 THE 3-STEP CHECKLIST

### ✅ STEP 1: DeepSeek Primary
1. Open [`transcript_hi.txt`](#)
2. Use **PROMPT A** (below) on [chat.deepseek.com](https://chat.deepseek.com)
3. Save result as `transcript_en_deepseek.txt`

### ✅ STEP 2: Google Verification
1. Paste Hindi into [Google Translate](https://translate.google.com)
2. Scan for mismatches (e.g., Neeraj vs Nile)
3. Keep mental or text notes of errors

### ✅ STEP 3: Final Correction
1. Use **PROMPT B** (below) on [chat.deepseek.com](https://chat.deepseek.com)
2. Save final result as `transcript_en_final.txt`

---

## 🧠 PROMPT A (PRIMARY TRANSLATION)
```text
You are an expert professional Hindi → English translator.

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
8. Technical words must be correct (Laptop, QWERTY, Command Prompt, etc.)
9. Proper names must stay as names (e.g., नीरज = Neeraj, not Nile)
10. This is a WORD-FOR-WORD TRANSLATION, not a rewrite

OUTPUT FORMAT:
[HH:MM:SS] English translation

Hindi Transcript:
<<< PASTE transcript_hi.txt HERE >>>
```

---

## 🧠 PROMPT B (FINAL VERIFICATION)
```text
You are a TRANSLATION VERIFIER.

TASK:
Verify the English translation against the original Hindi transcript and FIX ERRORS.

STRICT RULES:
1. Do NOT retranslate everything
2. Do NOT rewrite correct lines
3. ONLY correct wrong words or phrases
4. Focus on names, technical terms, and spoken Hindi errors
5. Keep timestamps EXACTLY unchanged
6. Do NOT change line order
7. Do NOT remove or add lines

INPUT 1 – Original Hindi:
<<< PASTE transcript_hi.txt >>>

INPUT 2 – Current English:
<<< PASTE transcript_en_deepseek.txt >>>

OUTPUT:
Return ONLY the corrected English transcript.
```

---

## 🏁 RAG READINESS
Once `transcript_en_final.txt` is saved, run:
`python prepare_for_rag.py`
to create your **KNOWLEDGE_BLOCK.json**.
