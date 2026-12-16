"""
Pack normalized animation frames into horizontal transparent PNG sprite strips
and emit engine-ready metadata JSON.

Usage:
    python tools/generate_spritesheets.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

import numpy as np
from PIL import Image


ANIM_DEFAULTS: Dict[str, Dict[str, object]] = {
    "idle": {"fps": 10, "loop": True, "label": "Idle (Breathing)"},
    "jump": {"fps": 12, "loop": False, "label": "Jump (Launch & Arc)"},
    "landing": {"fps": 14, "loop": False, "label": "Landing (Impact & Recover)"},
    "expressions": {"fps": 2, "loop": True, "label": "Expressions (Neutral/Happy/Surprised/Angry)"},
}


def natural_frame_sort(path: Path) -> int:
    m = re.search(r"_(\d+)\.png$", path.name)
    return int(m.group(1)) if m else 0


def build_sprite_strip(frame_paths: List[Path], out_path: Path) -> Dict[str, object]:
    """Validate frame uniformity and pack horizontally into a single RGBA strip."""
    if not frame_paths:
        raise ValueError(f"No frames supplied for {out_path}")

    frames = [Image.open(p).convert("RGBA") for p in frame_paths]
    fw, fh = frames[0].size
    for p, f in zip(frame_paths, frames):
        if f.size != (fw, fh):
            raise ValueError(f"Dimension mismatch in {p}: expected {(fw, fh)}, got {f.size}")

    strip_w = fw * len(frames)
    strip = Image.new("RGBA", (strip_w, fh), (0, 0, 0, 0))
    for idx, frame in enumerate(frames):
        strip.paste(frame, (idx * fw, 0))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    strip.save(out_path, "PNG")

    arr = np.array(strip)
    return {
        "frame_width": fw,
        "frame_height": fh,
        "frame_count": len(frames),
        "sheet_width": strip_w,
        "sheet_height": fh,
        "alpha_min": int(arr[:, :, 3].min()),
        "alpha_max": int(arr[:, :, 3].max()),
        "frames": [p.name for p in frame_paths],
    }


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    anim_root = root / "animations"
    sheet_root = root / "spritesheets"
    sheet_root.mkdir(parents=True, exist_ok=True)

    metadata: Dict[str, object] = {
        "character": "QuadB Obsidian Slime",
        "pivot": {"x": 128, "y": 224, "normalized_x": 0.5, "normalized_y": 0.875},
        "animations": {},
    }

    for anim_dir in sorted(anim_root.iterdir()):
        if not anim_dir.is_dir():
            continue
        anim_name = anim_dir.name
        frame_paths = sorted(
            [p for p in anim_dir.glob(f"{anim_name}_*.png") if p.is_file()],
            key=natural_frame_sort,
        )
        if not frame_paths:
            continue

        out_strip = sheet_root / f"{anim_name}.png"
        info = build_sprite_strip(frame_paths, out_strip)
        defaults = ANIM_DEFAULTS.get(anim_name, {"fps": 12, "loop": True, "label": anim_name.title()})
        metadata["animations"][anim_name] = {
            "label": defaults["label"],
            "spritesheet": f"spritesheets/{anim_name}.png",
            "fps": defaults["fps"],
            "loop": defaults["loop"],
            **info,
        }
        print(
            f"Exported {out_strip.name}: {info['sheet_width']}x{info['sheet_height']} "
            f"({info['frame_count']} frames @ {info['frame_width']}x{info['frame_height']})"
        )

    meta_path = sheet_root / "metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Wrote sprite sheet metadata: {meta_path}")


if __name__ == "__main__":
    main()
