"""
Render optional expression variations (Neutral, Happy, Surprised, Angry)
on the finalized master obsidian slime rig.

Run only after mandatory animations (idle, jump, landing) pass QA.
"""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

from render_animations import PoseParams, deform_frame, extract_body_and_eyes


def make_custom_eye_layer(
    shape: Tuple[int, int],
    kind: str,
) -> np.ndarray:
    """Draw crisp 1024x1024 pure-white 3/4-perspectived expression eyes matching master spacing."""
    h, w = shape
    # Render 2x supersampled for silky anti-aliased edges
    ss = 2
    canvas = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # Master eye centers in 1024 space: Left=(671, 723), Right=(832, 719)
    if kind == "happy":
        # Upward joyful crescent arcs (^ ^) matching 3/4 width/foreshortening
        # Left happy eye
        pts_l = [
            (614 * ss, 738 * ss),
            (634 * ss, 696 * ss),
            (674 * ss, 678 * ss),
            (718 * ss, 692 * ss),
            (736 * ss, 730 * ss),
            (704 * ss, 714 * ss),
            (674 * ss, 706 * ss),
            (642 * ss, 716 * ss),
        ]
        # Right happy eye (foreshortened)
        pts_r = [
            (796 * ss, 728 * ss),
            (808 * ss, 692 * ss),
            (832 * ss, 678 * ss),
            (852 * ss, 692 * ss),
            (856 * ss, 724 * ss),
            (842 * ss, 708 * ss),
            (828 * ss, 704 * ss),
            (812 * ss, 712 * ss),
        ]
        draw.polygon(pts_l, fill=(255, 255, 255, 255))
        draw.polygon(pts_r, fill=(255, 255, 255, 255))

    elif kind == "surprised":
        # Tall wide pure-white ovals (no pupils) preserving 3/4 placement & foreshortening
        draw.ellipse([624 * ss, 648 * ss, 718 * ss, 760 * ss], fill=(255, 255, 255, 255))
        draw.ellipse([796 * ss, 654 * ss, 854 * ss, 754 * ss], fill=(255, 255, 255, 255))

    elif kind == "angry":
        # Sharper, steeper fierce inward-slanted wedge eyes
        pts_l = [
            (604 * ss, 662 * ss),
            (742 * ss, 726 * ss),
            (734 * ss, 752 * ss),
            (682 * ss, 756 * ss),
            (634 * ss, 732 * ss),
        ]
        pts_r = [
            (794 * ss, 724 * ss),
            (858 * ss, 664 * ss),
            (854 * ss, 720 * ss),
            (830 * ss, 748 * ss),
            (802 * ss, 746 * ss),
        ]
        draw.polygon(pts_l, fill=(255, 255, 255, 255))
        draw.polygon(pts_r, fill=(255, 255, 255, 255))

    out = canvas.resize((w, h), Image.Resampling.LANCZOS)
    return np.array(out)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    master_path = root / "character" / "refined_character.png"
    body_layer, master_eyes, bbox, eye_center = extract_body_and_eyes(master_path)

    raw_dir = root / "animations" / "expressions" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    specs = [
        ("neutral", master_eyes, PoseParams()),
        ("happy", make_custom_eye_layer(master_eyes.shape[:2], "happy"), PoseParams(sx=0.98, sy=1.04, crown_taper=0.01, eye_dy=-4.0)),
        ("surprised", make_custom_eye_layer(master_eyes.shape[:2], "surprised"), PoseParams(sx=0.94, sy=1.08, crown_taper=0.04, eye_dy=-8.0)),
        ("angry", make_custom_eye_layer(master_eyes.shape[:2], "angry"), PoseParams(sx=1.06, sy=0.92, base_spread=0.05, eye_dy=6.0)),
    ]

    for idx, (label, eye_lyr, pose) in enumerate(specs):
        frame = deform_frame(body_layer, eye_lyr, bbox, eye_center, pose)
        out_path = raw_dir / f"expressions_{idx:02d}.png"
        frame.save(out_path, "PNG")
        print(f"Rendered expression {idx:02d} ({label}) -> {out_path.name}")


if __name__ == "__main__":
    main()

