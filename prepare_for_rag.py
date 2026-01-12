from pathlib import Path
import json

def convert_to_rag(video_id):
    folder = Path(f"extracted_videos/{video_id}")
    final_en = folder / "transcript_en_final.txt"
    metadata_file = folder / "metadata.json"
    rag_out = folder / "KNOWLEDGE_BLOCK.json"

    if not final_en.exists():
        print(f"❌ Error: {final_en.name} not found. Complete your DeepSeek manual steps first!")
        return

    # Load Metadata
    metadata = {}
    if metadata_file.exists():
        with open(metadata_file, "r", encoding="utf-8") as f:
            metadata = json.load(f)

    # Load English Final
    with open(final_en, "r", encoding="utf-8") as f:
        content = f.read()

    # Create the Knowledge Block
    knowledge_block = {
        "source": f"https://youtube.com/watch?v={video_id}",
        "title": metadata.get("title", "Unknown Video"),
        "description": metadata.get("description", ""),
        "full_transcript": content,
        "type": "educational_transcript",
        "format": "timestamped_text"
    }

    with open(rag_out, "w", encoding="utf-8") as f:
        json.dump(knowledge_block, f, indent=4)

    print(f"\n✅ RAG-READY! Your knowledge block is stored in: {rag_out.name}")
    print("👉 You can now upload this JSON to any AI (Claude/Gemini/GPT) to ask questions about the class.")

if __name__ == "__main__":
    # Example for your current video
    convert_to_rag("1DmslTj81gw")
