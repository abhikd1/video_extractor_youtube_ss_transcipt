import argparse
from extract_all import extract_all
from smart_frame_selector import run_phase1
from screenshot_consolidator import run_phase2
from ocr_processor import run_ocr

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--ocr", action="store_true")
    args = parser.parse_args()

    context = extract_all(args.url)

    raw_frames_dir = run_phase1(context)
    final_slides_dir = run_phase2(raw_frames_dir)

    if args.ocr:
        run_ocr(final_slides_dir)

    print("Knowledge Machine v3 COMPLETE")

if __name__ == "__main__":
    main()
