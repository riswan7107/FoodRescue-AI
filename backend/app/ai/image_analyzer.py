"""
OpenCV-based visual screening helper for uploaded food photographs.

IMPORTANT SAFETY NOTICE:
- This module performs deterministic computer-vision quality checks (resolution, blur/sharpness,
  exposure, colour anomaly ratios such as very low-saturation greenish/bluish/greyish patches that
  *may* warrant manual inspection for visible mould-like or discoloured surfaces).
- It CANNOT detect bacteria, pathogens, toxins, spoilage odour, temperature abuse, or invisible
  contamination. Human inspection and rule-based food safety verification are ALWAYS required.
"""

from pathlib import Path
from typing import Dict, Any, Optional
import cv2
import numpy as np


def analyze_food_image(image_path: Optional[str]) -> Dict[str, Any]:
    if not image_path:
        return {
            "analyzed": False,
            "status": "no_image",
            "flags": ["No food photograph uploaded for visual screening."],
            "metrics": {},
            "disclaimer": (
                "Visual screening could not run because no photograph was provided. "
                "Human inspection is required before any redistribution."
            ),
        }

    path = Path(image_path)
    if not path.exists():
        return {
            "analyzed": False,
            "status": "file_missing",
            "flags": ["Uploaded image file could not be read on server."],
            "metrics": {},
            "disclaimer": "Please re-upload the food photograph for visual review.",
        }

    try:
        img = cv2.imread(str(path))
        if img is None or img.size == 0:
            return {
                "analyzed": False,
                "status": "decode_error",
                "flags": ["Image format could not be decoded for analysis."],
                "metrics": {},
                "disclaimer": "Upload a valid JPEG, PNG, or WebP photograph.",
            }

        h, w = img.shape[:2]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

        # Sharpness via variance of Laplacian
        blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        # Brightness / exposure
        mean_brightness = float(np.mean(gray))
        mean_saturation = float(np.mean(hsv[:, :, 1]))

        # Colour anomaly heuristic: check for unusual dark-green / blue-grey fuzzy patches
        # (NOT a biological mould test — only flags unusual visual hues for human check)
        h_chan = hsv[:, :, 0]
        s_chan = hsv[:, :, 1]
        v_chan = hsv[:, :, 2]

        # Blue-green/teal low-brightness patches (uncommon in typical cooked South Indian meals)
        blue_green_mask = (h_chan >= 75) & (h_chan <= 130) & (s_chan >= 25) & (v_chan >= 25) & (v_chan <= 185)
        blue_green_ratio = float(np.sum(blue_green_mask) / (h * w))

        # Very dark/charred/shadowed pixel ratio
        dark_ratio = float(np.sum(v_chan < 35) / (h * w))

        # High-frequency local texture variance (can indicate clumping, fuzziness, or packaging damage)
        local_var = float(np.std(gray))

        flags = []
        visual_concern = False

        if w < 300 or h < 300:
            flags.append(f"Low image resolution ({w}x{h}px). Clearer, closer photographs are recommended.")
        if blur_score < 55.0:
            flags.append(f"Image appears blurry (sharpness score {blur_score:.1f}). Please upload a sharper photo for review.")
        if mean_brightness < 45.0:
            flags.append("Photograph is too dark to assess visible food condition reliably.")
        elif mean_brightness > 235.0:
            flags.append("Photograph is overexposed; visible details may be obscured.")
        if blue_green_ratio > 0.14:
            visual_concern = True
            flags.append(
                f"Unusual blue-green/grey-tinted regions detected ({blue_green_ratio * 100:.1f}% of frame). "
                "Manual inspection is required to rule out visible mould-like growth or packaging tint."
            )
        if dark_ratio > 0.55:
            flags.append(
                f"Large dark region detected ({dark_ratio * 100:.1f}% of frame). "
                "Verify food lighting and check for burnt or discoloured areas manually."
            )

        return {
            "analyzed": True,
            "engine": "opencv-visual-screening-v1",
            "status": "visual_concern_flagged" if visual_concern else ("quality_warning" if flags else "no_obvious_visual_anomaly"),
            "visual_concern": visual_concern,
            "flags": flags,
            "metrics": {
                "width": w,
                "height": h,
                "sharpness_laplacian": round(blur_score, 2),
                "mean_brightness": round(mean_brightness, 1),
                "mean_saturation": round(mean_saturation, 1),
                "texture_std": round(local_var, 1),
                "blue_green_patch_pct": round(blue_green_ratio * 100, 2),
                "dark_region_pct": round(dark_ratio * 100, 2),
            },
            "disclaimer": (
                "AI image screening only highlights visible characteristics (lighting, sharpness, colour patterns). "
                "It CANNOT detect bacteria, pathogens, toxins, odour, or invisible spoilage. "
                "Never rely on a photograph alone to declare food safe."
            ),
        }
    except Exception as e:
        return {
            "analyzed": False,
            "status": "error",
            "flags": [f"Image analysis encountered an error: {str(e)}"],
            "metrics": {},
            "disclaimer": "Manual visual inspection is required.",
        }
