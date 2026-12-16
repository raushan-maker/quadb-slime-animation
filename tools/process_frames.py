"""
Validate, clean, and normalize individual animation frames onto a 256x256 RGBA canvas.

Usage:
    python tools/process_frames.py [--target-size 256] [--animations idle jump landing]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

import cv2
import numpy as np
from PIL import Image


def clean_and_normalize_frame(
    src_path: Path,
    target_size: int = 256,
    source_canvas: int = 1024,
) -> Dict[str, object]:
    """Validate RGBA, clean stray dust/fringe, check clipping, and downsample proportionally."""
    img = Image.open(src_path).convert("RGBA")
    arr = np.array(img)
    h, w = arr.shape[:2]

    # Remove stray disconnected alpha noise (< 40 px)
    alpha = arr[:, :, 3]
    bin_mask = (alpha > 8).astype(np.uint8)
    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(bin_mask, connectivity=8)
    if n_lbl > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        keep = [idx + 1 for idx, area in enumerate(areas) if area >= 40]
        keep_mask = np.isin(labels, keep)
        arr[:, :, 3][~keep_mask] = 0

    # Check boundary clipping on source frame
    ys, xs = np.where(arr[:, :, 3] > 8)
    if len(ys) == 0:
        raise ValueError(f"Frame has no visible foreground pixels: {src_path}")

    clipped = (
        int(xs.min()) <= 1
        or int(xs.max()) >= w - 2
        or int(ys.min()) <= 1
        or int(ys.max()) >= h - 2
    )
    if clipped:
        raise ValueError(
            f"Frame {src_path.name} clips canvas edge: bbox=({xs.min()},{ys.min()})..({xs.max()},{ys.max()})"
        )

    cleaned = Image.fromarray(arr, "RGBA")

    # Proportional scale without distortion (uniform factor on square canvas preserves exact pivot)
    if w == h == source_canvas:
        out_img = cleaned.resize((target_size, target_size), Image.Resampling.LANCZOS)
    elif w == h == target_size:
        out_img = cleaned
    else:
        # Fit proportionally onto target_size x target_size while preserving aspect ratio
        scale = min(target_size / w, target_size / h)
        nw, nh = int(round(w * scale)), int(round(h * scale))
        resized = cleaned.resize((nw, nh), Image.Resampling.LANCZOS)
        out_img = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
        out_img.paste(resized, ((target_size - nw) // 2, (target_size - nh) // 2), resized)

    out_arr = np.array(out_img)
    oys, oxs = np.where(out_arr[:, :, 3] > 10)
    return {
        "image": out_img,
        "bbox": [int(oxs.min()), int(oys.min()), int(oxs.max()), int(oys.max())],
        "width": int(oxs.max() - oxs.min() + 1),
        "height": int(oys.max() - oys.min() + 1),
        "bottom_y": int(oys.max()),
        "alpha_min": int(out_arr[:, :, 3].min()),
        "alpha_max": int(out_arr[:, :, 3].max()),
    }


def process_animation(root: Path, anim_name: str, target_size: int = 256) -> List[Dict[str, object]]:
    """Process all raw frames for one animation into normalized 256x256 PNGs."""
    anim_dir = root / "animations" / anim_name
    raw_dir = anim_dir / "raw"
    raw_files = sorted(raw_dir.glob("*.png"))
    if not raw_files:
        raise FileNotFoundError(f"No raw PNG frames found in {raw_dir}")

    records = []
    for idx, src in enumerate(raw_files):
        info = clean_and_normalize_frame(src, target_size=target_size)
        out_name = f"{anim_name}_{idx:02d}.png"
        out_path = anim_dir / out_name
        info["image"].save(out_path, "PNG")
        records.append(
            {
                "file": out_name,
                "bbox": info["bbox"],
                "sprite_w": info["width"],
                "sprite_h": info["height"],
                "bottom_y": info["bottom_y"],
                "alpha_min": info["alpha_min"],
                "alpha_max": info["alpha_max"],
            }
        )
    print(f"Processed {len(records)} frames for '{anim_name}' ({target_size}x{target_size} RGBA)")
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize animation frames to 256x256 RGBA.")
    parser.add_argument("--target-size", type=int, default=256)
    parser.add_argument("--animations", nargs="+", default=["idle", "jump", "landing"])
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    manifest: Dict[str, object] = {}
    for anim in args.animations:
        raw_dir = root / "animations" / anim / "raw"
        if raw_dir.exists():
            manifest[anim] = process_animation(root, anim, target_size=args.target_size)

    manifest_path = root / "animations" / "frame_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote frame manifest: {manifest_path}")


if __name__ == "__main__":
    main()

