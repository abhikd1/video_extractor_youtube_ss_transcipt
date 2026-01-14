import cv2
import numpy as np
from pathlib import Path
import os

# --- THE COMPLETION BRAIN (Phase 2) ---
# Job: Reduce noise, Find final states, Deduplicate smartly.
# Architecture: Standard Dedup OR Continuity Latching (Selected by Mode)

def dhash(image, hash_size=8):
    resized = cv2.resize(image, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    return diff

def phash(image, hash_size=8, highfreq_factor=4):
    img_size = hash_size * highfreq_factor
    resized = cv2.resize(image, (img_size, img_size), interpolation=cv2.INTER_AREA)
    dct = cv2.dct(np.float32(resized))
    dctlowfreq = dct[:hash_size, :hash_size]
    med = np.median(dctlowfreq)
    return dctlowfreq > med

def phash_dist(hash1, hash2):
    return np.count_nonzero(hash1 != hash2)

def center_intelligence_density(img):
    h, w = img.shape
    h_start, h_end = int(h * 0.30), int(h * 0.70)
    w_start, w_end = int(w * 0.30), int(w * 0.70)
    roi = img[h_start:h_end, w_start:w_end]
    edges = cv2.Canny(roi, 50, 150)
    return np.sum(edges > 0) / (roi.size + 1)

def run_phase2(raw_dir: Path, mode_config=None):
    final_dir = raw_dir.parent / "final"
    final_dir.mkdir(exist_ok=True, parents=True)
    
    if mode_config is None: mode_config = {}
        
    PH_THRESH = mode_config.get("phash_threshold", 8)
    DH_THRESH = mode_config.get("dhash_threshold", 3)
    EDGE_BIAS = mode_config.get("edge_bias", True)
    VIDEO_FPS = mode_config.get("video_fps", 30.0)
    GLOBAL_DEDUPE = mode_config.get("global_dedupe", False)
    LATCHING = mode_config.get("continuity_latching", False)
    MIN_DELTA = mode_config.get("min_content_delta", 0.12)

    # 1. Clean up
    for f in final_dir.glob("*.png"): os.remove(f)
    
    files = sorted(raw_dir.glob("*.npy"))
    if not files: return final_dir

    strategy_name = "LATCHING (Intermediate-Aware)" if LATCHING else "STANDARD"
    print(f"   [Phase 2] COMPLETION BRAIN: Using {strategy_name} logic...")

    final_winners = []
    kept_hashes = []
    last_kept = None

    def get_frame_info(f_path):
        img = np.load(str(f_path))
        try:
            f_idx = int(f_path.name.split("_")[1])
            ts = f_idx / VIDEO_FPS
        except: ts = 0
        return {
            "img": img,
            "ph": phash(img),
            "dh": dhash(img),
            "ts": ts,
            "ci": center_intelligence_density(img)
        }

    for f_path in files:
        curr = get_frame_info(f_path)
        if last_kept is None:
            final_winners.append(curr); kept_hashes.append(curr["ph"]); last_kept = curr
            continue

        dist = phash_dist(last_kept["ph"], curr["ph"])
        ci_delta = (curr["ci"] - last_kept["ci"]) / (last_kept["ci"] + 1e-6)

        if LATCHING:
            # --- LATCHING LOGIC (Expert Mode) ---
            # Treat board growth as evolution unless massive jump
            same_scene = (dist <= PH_THRESH) or (ci_delta > 0 and dist <= (PH_THRESH * 2.5))
            if same_scene:
                if ci_delta > MIN_DELTA: # Usually 0.40 for latching
                    final_winners.append(curr); kept_hashes.append(curr["ph"]); last_kept = curr
                elif curr["ci"] > last_kept["ci"]:
                    final_winners[-1] = curr; kept_hashes[-1] = curr["ph"]; last_kept = curr
                continue
        else:
            # --- STANDARD LOGIC (Original) ---
            dh_dist = np.count_nonzero(last_kept["dh"] != curr["dh"])
            is_dupe = (dh_dist <= DH_THRESH and dist <= PH_THRESH)
            if is_dupe:
                if EDGE_BIAS and curr["ci"] > last_kept["ci"]:
                    final_winners[-1] = curr; kept_hashes[-1] = curr["ph"]; last_kept = curr
                continue

        # New state detected
        final_winners.append(curr); kept_hashes.append(curr["ph"]); last_kept = curr

    # Global Pass
    if GLOBAL_DEDUPE:
        print(f"   [Phase 2] Global Dedupe Pass...")
        unique_final = []; unique_hashes = []
        for winner in final_winners:
            is_gd = False
            for uh in unique_hashes:
                if phash_dist(uh, winner["ph"]) <= PH_THRESH: is_gd = True; break
            if not is_gd: unique_final.append(winner); unique_hashes.append(winner["ph"])
        final_winners = unique_final

    # Save
    for idx, winner in enumerate(final_winners):
        cv2.imwrite(str(final_dir / f"slide_{idx:03d}.png"), winner["img"])

    print(f"   [Phase 2] Success! {len(files)} -> {len(final_winners)} slides.")
    return final_dir