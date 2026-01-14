#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate HTML comparison of consolidation results
"""

import sys
import os
from pathlib import Path
import base64

if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    sys.stdout.reconfigure(encoding='utf-8')


def image_to_base64(image_path):
    """Convert image to base64 for embedding in HTML"""
    with open(image_path, 'rb') as f:
        return base64.b64encode(f.read()).decode()


def generate_comparison_html(original_dir, aggressive_dir, output_html):
    """Generate HTML comparison"""
    original_path = Path(original_dir)
    aggressive_path = Path(aggressive_dir)
    
    original_slides = sorted(original_path.glob("*.png"))
    aggressive_slides = sorted(aggressive_path.glob("*.png"))
    
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Consolidation Comparison</title>
    <style>
        body {{
            font-family: 'Segoe UI', Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background: #1a1a1a;
            color: #fff;
        }}
        .header {{
            text-align: center;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 10px;
            margin-bottom: 30px;
        }}
        .stats {{
            display: flex;
            justify-content: space-around;
            margin: 20px 0;
            gap: 20px;
        }}
        .stat-box {{
            background: #2a2a2a;
            padding: 20px;
            border-radius: 10px;
            flex: 1;
            text-align: center;
        }}
        .stat-number {{
            font-size: 48px;
            font-weight: bold;
            color: #667eea;
        }}
        .comparison {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin: 20px 0;
        }}
        .column {{
            background: #2a2a2a;
            padding: 20px;
            border-radius: 10px;
        }}
        .column h2 {{
            margin-top: 0;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }}
        .slide {{
            margin: 15px 0;
            background: #1a1a1a;
            padding: 10px;
            border-radius: 5px;
        }}
        .slide img {{
            width: 100%;
            border-radius: 5px;
            border: 2px solid #444;
        }}
        .slide-label {{
            margin-top: 5px;
            font-size: 12px;
            color: #888;
        }}
        .highlight {{
            background: #334455;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🔍 Consolidation Algorithm Comparison</h1>
        <p>Original vs Aggressive Mode</p>
    </div>
    
    <div class="stats">
        <div class="stat-box">
            <div class="stat-number">{len(original_slides)}</div>
            <div>Original Slides</div>
        </div>
        <div class="stat-box">
            <div class="stat-number">{len(aggressive_slides)}</div>
            <div>Aggressive Slides</div>
        </div>
        <div class="stat-box">
            <div class="stat-number">{len(original_slides) - len(aggressive_slides)}</div>
            <div>Slides Removed</div>
        </div>
    </div>
    
    <div class="comparison">
        <div class="column">
            <h2>🔵 Original (Conservative)</h2>
            <p><strong>Settings:</strong> SSIM 0.95, Ink 3%</p>
"""
    
    for slide in original_slides:
        img_b64 = image_to_base64(slide)
        html += f"""
            <div class="slide">
                <img src="data:image/png;base64,{img_b64}" alt="{slide.name}">
                <div class="slide-label">{slide.name}</div>
            </div>
"""
    
    html += """
        </div>
        <div class="column">
            <h2>🔴 Aggressive (Smart)</h2>
            <p><strong>Settings:</strong> SSIM 0.85, Ink 1%, pHash, Temporal</p>
"""
    
    for slide in aggressive_slides:
        img_b64 = image_to_base64(slide)
        html += f"""
            <div class="slide">
                <img src="data:image/png;base64,{img_b64}" alt="{slide.name}">
                <div class="slide-label">{slide.name}</div>
            </div>
"""
    
    html += """
        </div>
    </div>
</body>
</html>
"""
    
    with open(output_html, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✅ HTML comparison generated: {output_html}")
    print(f"   Open in browser to view side-by-side comparison")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python generate_comparison_html.py <original_dir> <aggressive_dir> [output.html]")
        print("\nExample:")
        print("  python generate_comparison_html.py runs/ZhowkUlvcwI/frames/final_original runs/ZhowkUlvcwI/frames/final comparison.html")
        sys.exit(1)
    
    original_dir = sys.argv[1]
    aggressive_dir = sys.argv[2]
    output_html = sys.argv[3] if len(sys.argv) > 3 else "comparison.html"
    
    generate_comparison_html(original_dir, aggressive_dir, output_html)
