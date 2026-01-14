import cv2
import numpy as np
from pathlib import Path

final_dir = Path("runs/5Vc7_RzspqY/frames/final")
files = sorted(final_dir.glob("*.png"))

if len(files) < 2:
    print("Not enough files to compare.")
    exit()

hasher = cv2.img_hash.BlockMeanHash_create()

for i in range(len(files) - 1):
    img1 = cv2.imread(str(files[i]))
    img2 = cv2.imread(str(files[i+1]))
    
    h1 = hasher.compute(img1)
    h2 = hasher.compute(img2)
    
    dist = hasher.compare(h1, h2)
    print(f"Distance between {files[i].name} and {files[i+1].name}: {dist}")
