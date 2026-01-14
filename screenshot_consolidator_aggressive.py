import cv2
import numpy as np
from pathlib import Path
from skimage.metrics import structural_similarity as ssim

# ===== AGGRESSIVE TUNING =====
SSIM_THRESHOLD = 0.85           # Lower = more aggressive (was 0.95)
INK_GROWTH_RATIO = 1.01         # Lower = more aggressive (was 1.03)
MIN_TIME_GAP = 2.0              # Minimum seconds between slides
PERCEPTUAL_HASH_THRESHOLD = 8   # For duplicate detection

def compute_phash(image, hash_size=8):
    """Compute perceptual hash for duplicate detection"""
    # Resize to hash_size x hash_size
    resized = cv2.resize(image, (hash_size, hash_size), interpolation=cv2.INTER_AREA)
    
    # Convert to grayscale if needed
    if len(resized.shape) == 3:
        resized = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    
    # Compute DCT
    dct = cv2.dct(np.float32(resized))
    
    # Get top-left 8x8
    dct_low = dct[:hash_size, :hash_size]
    
    # Compute median
    median = np.median(dct_low)
    
    # Create hash
    hash_val = dct_low > median
    return hash_val.flatten()


def hamming_distance(hash1, hash2):
    """Compute hamming distance between two hashes"""
    return np.sum(hash1 != hash2)


def extract_frame_time(filename):
    """Extract timestamp from frame filename if available"""
    # Format: frame_00123_N.png or slide_003.png
    try:
        if 'frame_' in filename:
            # Extract frame number and convert to approximate time
            frame_num = int(filename.split('_')[1])
            return frame_num * 0.2  # Assuming 5 FPS
        return 0
    except:
        return 0


def run_phase2_aggressive(raw_dir: Path):
    """
    AGGRESSIVE Phase 2 Consolidation
    
    Changes from original:
    1. Lower SSIM threshold (0.85 instead of 0.95)
    2. Lower ink growth requirement (1% instead of 3%)
    3. Perceptual hash for near-duplicate detection
    4. Temporal grouping (minimum time gap)
    5. Progressive build detection (keeps only final state)
    """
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
    dh, dw = int(h*0.1), int(w*0.1)
    curr_masked = curr_gray[dh:h-dh, dw:w-dw]
    curr_is_scroll = "_S" in files[0].name
    curr_phash = compute_phash(curr_masked)
    curr_time = extract_frame_time(files[0].name)

    for i in range(1, len(files)):
        next_img = cv2.imread(str(files[i]))
        next_gray = cv2.cvtColor(next_img, cv2.COLOR_BGR2GRAY)
        next_masked = next_gray[dh:h-dh, dw:w-dw]
        next_is_scroll = "_S" in files[i].name
        next_phash = compute_phash(next_masked)
        next_time = extract_frame_time(files[i].name)

        # ---- SAFETY: Skip if shape mismatch ----
        if curr_masked.shape != next_masked.shape:
            kept_files.append(files[i])
            curr_masked = next_masked.copy()
            curr_is_scroll = next_is_scroll
            curr_phash = next_phash
            curr_time = next_time
            continue

        # ---- PERCEPTUAL HASH CHECK (Fast duplicate detection) ----
        hash_dist = hamming_distance(curr_phash, next_phash)
        
        if hash_dist <= PERCEPTUAL_HASH_THRESHOLD:
            # Very similar by perceptual hash - likely same slide
            # Apply ink growth rule
            curr_edges = cv2.Canny(curr_masked, 50, 150)
            next_edges = cv2.Canny(next_masked, 50, 150)
            curr_ink = np.count_nonzero(curr_edges)
            next_ink = np.count_nonzero(next_edges)
            
            if next_ink >= (curr_ink * INK_GROWTH_RATIO):
                # Progressive build - replace with newer
                kept_files[-1] = files[i]
                curr_masked = next_masked.copy()
                curr_phash = next_phash
                curr_time = next_time
            # else: keep current (noise/cursor/minor change)
            continue

        # ---- STRUCTURAL SIMILARITY CHECK ----
        score = ssim(curr_masked, next_masked)

        # Ink density (Canny edges)
        curr_edges = cv2.Canny(curr_masked, 50, 150)
        next_edges = cv2.Canny(next_masked, 50, 150)
        curr_ink = np.count_nonzero(curr_edges)
        next_ink = np.count_nonzero(next_edges)

        # ---- TEMPORAL GROUPING ----
        time_gap = next_time - curr_time

        # ==== AGGRESSIVE DECISION ENGINE ====
        if score > SSIM_THRESHOLD:  # Similar layout (0.85 threshold)
            if next_is_scroll or curr_is_scroll:
                # Scrolled views → always keep both
                kept_files.append(files[i])
                curr_masked = next_masked.copy()
                curr_is_scroll = next_is_scroll
                curr_phash = next_phash
                curr_time = next_time
            elif time_gap < MIN_TIME_GAP:
                # Same temporal cluster - apply superset rule
                if next_ink >= (curr_ink * INK_GROWTH_RATIO):
                    # Progressive build - replace
                    kept_files[-1] = files[i]
                    curr_masked = next_masked.copy()
                    curr_phash = next_phash
                    curr_time = next_time
                # else: keep current (minor change)
            else:
                # Different temporal cluster - keep both
                kept_files.append(files[i])
                curr_masked = next_masked.copy()
                curr_is_scroll = next_is_scroll
                curr_phash = next_phash
                curr_time = next_time
        else:
            # New slide or significant layout change → keep
            kept_files.append(files[i])
            curr_masked = next_masked.copy()
            curr_is_scroll = next_is_scroll
            curr_phash = next_phash
            curr_time = next_time

    # Save final clean slides
    for idx, fpath in enumerate(kept_files):
        img = cv2.imread(str(fpath))
        cv2.imwrite(str(final_dir / f"slide_{idx:03d}.png"), img)

    reduction = ((len(files) - len(kept_files)) / len(files)) * 100
    print(f"   Saved {len(kept_files)} unique slides (reduced {reduction:.1f}%)")
    return final_dir


# Keep original for compatibility
def run_phase2(raw_dir: Path):
    """Original Phase 2 - calls aggressive version"""
    return run_phase2_aggressive(raw_dir)
