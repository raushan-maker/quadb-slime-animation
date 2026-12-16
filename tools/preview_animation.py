"""
Generate animated GIF previews and an annotated QA contact sheet from exported sprite strips.

Usage:
    python tools/preview_animation.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import List

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def get_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def slice_strip(strip_path: Path, fw: int, fh: int, count: int) -> List[Image.Image]:
    strip = Image.open(strip_path).convert("RGBA")
    return [strip.crop((i * fw, 0, (i + 1) * fw, fh)) for i in range(count)]


def export_gif(frames: List[Image.Image], out_path: Path, fps: int, bg_rgb=(57, 76, 118)) -> None:
    """Composite frames onto game-context slate backdrop with ground floor for clean GIF playback."""
    rendered: List[Image.Image] = []
    duration_ms = max(20, int(round(1000.0 / fps)))
    for frame in frames:
        fw, fh = frame.size
        bg = Image.new("RGBA", (fw, fh), (*bg_rgb, 255))
        draw = ImageDraw.Draw(bg)
        # Draw subtle ground floor below pivot y=224
        draw.rectangle([0, 224, fw, fh], fill=(12, 14, 20, 255))
        draw.line([(0, 224), (fw, 224)], fill=(86, 101, 130, 140), width=1)
        bg.alpha_composite(frame)
        rendered.append(bg.convert("P", palette=Image.Palette.ADAPTIVE, colors=256))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    rendered[0].save(
        out_path,
        save_all=True,
        append_images=rendered[1:],
        duration=duration_ms,
        loop=0,
        optimize=False,
    )
    print(f"Exported GIF: {out_path.name} ({len(frames)} frames @ {fps} FPS)")


def export_contact_sheet(root: Path, metadata: dict, out_path: Path) -> None:
    """Produce annotated contact sheet showing every animation strip frame with pivot & bbox."""
    anims = metadata["animations"]
    max_cols = max(info["frame_count"] for info in anims.values())
    cell = 180
    pad = 16
    left_margin = 200
    header_h = 84
    row_h = cell + 46

    width = left_margin + max_cols * (cell + pad) + 24
    height = header_h + len(anims) * row_h + 24
    sheet = Image.new("RGB", (width, height), (18, 21, 28))
    draw = ImageDraw.Draw(sheet)

    f_title = get_font(24, bold=True)
    f_h2 = get_font(16, bold=True)
    f_small = get_font(12, bold=False)

    draw.text((24, 18), "QUADB SLIME — ANIMATION CONTACT SHEET & QA GRID", font=f_title, fill=(240, 244, 252))
    draw.text(
        (24, 48),
        "Cyan line: Ground pivot Y=224  |  Green dashed/box: Sprite bounds  |  All frames 256x256 RGBA",
        font=f_small,
        fill=(165, 178, 202),
    )

    y = header_h
    for anim_name, info in anims.items():
        strip_path = root / info["spritesheet"]
        frames = slice_strip(strip_path, info["frame_width"], info["frame_height"], info["frame_count"])

        # Row label
        draw.text((24, y + 20), anim_name.upper(), font=f_h2, fill=(140, 205, 255))
        draw.text((24, y + 44), f"{info['frame_count']} frames @ {info['fps']} FPS", font=f_small, fill=(190, 200, 220))
        draw.text((24, y + 62), f"{info['sheet_width']}x{info['sheet_height']} px", font=f_small, fill=(145, 158, 180))
        draw.text((24, y + 80), f"Loop: {'Yes' if info['loop'] else 'One-shot'}", font=f_small, fill=(145, 158, 180))

        for idx, frame in enumerate(frames):
            cx = left_margin + idx * (cell + pad)
            tile = Image.new("RGBA", (256, 256), (48, 62, 94, 255))
            td = ImageDraw.Draw(tile)
            td.line([(0, 224), (256, 224)], fill=(110, 210, 255, 180), width=2)
            td.line([(128, 0), (128, 256)], fill=(110, 210, 255, 70), width=1)
            tile.alpha_composite(frame)

            arr = np.array(frame)
            ys, xs = np.where(arr[:, :, 3] > 10)
            if len(ys):
                td = ImageDraw.Draw(tile)
                td.rectangle([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], outline=(90, 230, 140, 160), width=2)

            thumb = tile.resize((cell, cell), Image.Resampling.LANCZOS).convert("RGB")
            sheet.paste(thumb, (cx, y))
            draw.rectangle([cx, y, cx + cell, y + cell], outline=(62, 72, 92), width=1)
            draw.text((cx + 4, y + cell + 5), f"#{idx:02d} ({int(xs.max()-xs.min()+1)}x{int(ys.max()-ys.min()+1)})", font=f_small, fill=(205, 214, 232))

        y += row_h

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "PNG")
    print(f"Exported contact sheet: {out_path}")


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    meta_path = root / "spritesheets" / "metadata.json"
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))

    preview_dir = root / "previews"
    for anim_name, info in metadata["animations"].items():
        if anim_name == "expressions":
            continue
        frames = slice_strip(root / info["spritesheet"], info["frame_width"], info["frame_height"], info["frame_count"])
        export_gif(frames, preview_dir / f"{anim_name}.gif", fps=info["fps"])

    export_contact_sheet(root, metadata, preview_dir / "contact_sheet.png")


if __name__ == "__main__":
    main()

