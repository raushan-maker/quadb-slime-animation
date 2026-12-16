"""
Strict automated Technical & Visual QA validator for the QuadB Slime Assignment.
Verifies all deliverables, PNG RGBA transparency, sprite strip dimensions,
frame alignment, loop continuity, and metadata consistency.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    meta_path = root / "spritesheets" / "metadata.json"
    assert meta_path.exists(), f"Missing {meta_path}"
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))

    # 1. Required deliverables existence check
    required_files = [
        "README.md",
        "reference/original_reference.png",
        "character/refined_character.png",
        "character/character_comparison.png",
        "character/design_sheet.png",
        "spritesheets/idle.png",
        "spritesheets/jump.png",
        "spritesheets/landing.png",
        "spritesheets/expressions.png",
        "spritesheets/metadata.json",
        "previews/idle.gif",
        "previews/jump.gif",
        "previews/landing.gif",
        "previews/contact_sheet.png",
        "tools/render_animations.py",
        "tools/render_expressions.py",
        "tools/process_frames.py",
        "tools/generate_spritesheets.py",
        "tools/preview_animation.py",
        "viewer/index.html",
        "viewer/styles.css",
        "viewer/app.js",
        "documentation/design_decisions.md",
        "documentation/asset_specifications.md",
    ]
    missing = [f for f in required_files if not (root / f).exists() or (root / f).stat().st_size == 0]
    assert not missing, f"Missing or empty deliverables: {missing}"
    print(f"[PASS] All {len(required_files)} required files exist and are non-empty.")

    # 2. Validate master reference RGBA
    master = Image.open(root / "character" / "refined_character.png")
    assert master.mode == "RGBA" and master.size == (1024, 1024), f"Unexpected master: {master.size} {master.mode}"
    m_arr = np.array(master)
    assert m_arr[:, :, 3].min() == 0 and m_arr[:, :, 3].max() == 255
    print("[PASS] Master character refined_character.png is 1024x1024 RGBA with clean transparency.")

    # 3. Validate sprite strips against metadata & individual frames
    for anim, info in metadata["animations"].items():
        strip_path = root / info["spritesheet"]
        strip = Image.open(strip_path)
        expected_size = (info["frame_width"] * info["frame_count"], info["frame_height"])
        assert strip.mode == "RGBA", f"{anim} strip not RGBA"
        assert strip.size == expected_size, f"{anim} strip size {strip.size} != {expected_size}"
        s_arr = np.array(strip)
        assert s_arr[:, :, 3].min() == 0 and s_arr[:, :, 3].max() == 255

        # Verify each slice matches individual processed frame exactly
        for idx, fname in enumerate(info["frames"]):
            fpath = root / "animations" / anim / fname
            fimg = Image.open(fpath)
            assert fimg.mode == "RGBA" and fimg.size == (256, 256)
            sl = strip.crop((idx * 256, 0, (idx + 1) * 256, 256))
            assert np.array_equal(np.array(sl), np.array(fimg)), f"Mismatch in {anim} frame {idx}"

        print(
            f"[PASS] {anim}: {strip.size[0]}x{strip.size[1]} RGBA, "
            f"{info['frame_count']} frames verified against animations/{anim}/."
        )

    # 4. Validate Landing ends cleanly on Idle[0] pose
    idle0 = np.array(Image.open(root / "animations" / "idle" / "idle_00.png"))
    land_last = np.array(Image.open(root / "animations" / "landing" / "landing_06.png"))
    diff = np.abs(idle0.astype(int) - land_last.astype(int)).mean()
    assert diff < 0.5, f"Landing final frame diverges from Idle[0]: mean diff={diff}"
    print(f"[PASS] Landing->Idle transition verified (landing_06 vs idle_00 mean pixel diff={diff:.3f}).")


if __name__ == "__main__":
    main()

