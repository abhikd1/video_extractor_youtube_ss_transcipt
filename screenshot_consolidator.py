import cv2
import numpy as np
from pathlib import Path
from skimage.metrics import structural_similarity as ssim

INK_GROWTH_RATIO = 1.03  # Require 3% more ink to justify replacement

def run_phase2(raw_dir: Path):
    final_dir = raw_dir.parent / "final"
    final_dir.mkdir(exist_ok=True)

    files = sorted(raw_dir.glob("*.png"))
    print(f"   Found {len(files)} raw updates from Phase 1.")
    if not files:
        return final_dir

    kept_files = [files[0]]
    first_img = cv2.imread(str(files[0]))
    curr_gray = cv2.cvtColor(first_img, cv2.COLOR_BGR2GRAY)
    h, w = curr_gray.shape
    dh, dw = int(h * 0.1), int(w * 0.1)
    curr_masked = curr_gray[dh:h-dh, dw:w-dw]
    curr_is_scroll = "_S" in files[0].name

    for i in range(1, len(files)):
        next_img = cv2.imread(str(files[i]))
        next_gray = cv2.cvtColor(next_img, cv2.COLOR_BGR2GRAY)
        next_masked = next_gray[dh:h-dh, dw:w-dw]
        next_is_scroll = "_S" in files[i].name

        # ---- SAFETY: Skip if shape mismatch (e.g., resolution change) ----
        if curr_masked.shape != next_masked.shape:
            kept_files.append(files[i])
            curr_masked = next_masked.copy()
            curr_is_scroll = next_is_scroll
            continue

        # Structural similarity (layout match)
        score = ssim(curr_masked, next_masked)  # No full diff map → faster

        # Ink density (Canny edges)
        curr_edges = cv2.Canny(curr_masked, 50, 150)
        next_edges = cv2.Canny(next_masked, 50, 150)
        curr_ink = np.count_nonzero(curr_edges)
        next_ink = np.count_nonzero(next_edges)

        # ==== DECISION ENGINE ====
        if score > 0.95:
            # Same layout
            if next_is_scroll or curr_is_scroll:
                # Scrolled views → always keep both
                kept_files.append(files[i])
                curr_masked = next_masked.copy()
                curr_is_scroll = next_is_scroll
            else:
                # Non-scroll: apply superset rule with margin
                if next_ink >= (curr_ink * INK_GROWTH_RATIO):
                    kept_files[-1] = files[i]  # Replace with richer version
                    curr_masked = next_masked.copy()
                else:
                    # Noise, cursor blink, or erasure → keep prior
                    pass
        else:
            # New slide or significant layout change → keep
            kept_files.append(files[i])
            curr_masked = next_masked.copy()
            curr_is_scroll = next_is_scroll

    # Save final clean slides
    for idx, fpath in enumerate(kept_files):
        img = cv2.imread(str(fpath))
        cv2.imwrite(str(final_dir / f"slide_{idx:03d}.png"), img)

    print(f"   Saved {len(kept_files)} unique, information-dense slides.")
    return final_dir