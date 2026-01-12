import difflib
from pathlib import Path

def audit_transcripts(folder_path):
    folder = Path(folder_path)
    google_file = folder / "transcript_en_google_literal.txt"
    deepseek_file = folder / "transcript_en_deepseek.txt"
    audit_report = folder / "INTEGRITY_AUDIT_REPORT.txt"

    if not google_file.exists() or not deepseek_file.exists():
        print("❌ Audit Error: Both Google and DeepSeek files must exist in the folder!")
        return

    with open(google_file, "r", encoding="utf-8") as f:
        google_lines = f.readlines()
    with open(deepseek_file, "r", encoding="utf-8") as f:
        deepseek_lines = f.readlines()

    report = [
        "================================================",
        "TRANSCRIPT INTEGRITY AUDIT REPORT",
        "================================================\n",
        f"Comparing Literal (Google) vs Contextual (DeepSeek)\n"
    ]

    mismatches = 0
    # Check length
    if len(google_lines) != len(deepseek_lines):
        report.append(f"⚠️ LENGTH WARNING: Google has {len(google_lines)} lines, DeepSeek has {len(deepseek_lines)} lines.\n")

    # Check content line-by-line
    for i in range(min(len(google_lines), len(deepseek_lines))):
        g_line = google_lines[i].strip()
        d_line = deepseek_lines[i].strip()
        
        # If the lines are significantly different, flag them
        # (Using 0.6 similarity threshold as 'mismatch')
        ratio = difflib.SequenceMatcher(None, g_line, d_line).ratio()
        
        if ratio < 0.6:
            mismatches += 1
            report.append(f"--- Mismatch at Line {i+1} ---")
            report.append(f"Literal (G): {g_line}")
            report.append(f"Context (D): {d_line}\n")

    report.append(f"TOTAL MISMATCHES FOUND: {mismatches}")
    
    with open(audit_report, "w", encoding="utf-8") as f:
        f.write("\n".join(report))
    
    print(f"✅ Audit Complete! Found {mismatches} mismatches.")
    print(f"📄 Full report saved to: {audit_report.name}")

if __name__ == "__main__":
    audit_transcripts("extracted_videos/1DmslTj81gw")
