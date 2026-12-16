"""
Render squash-and-stretch animation frames from the finalized master slime asset.

Separates the approved 1024x1024 RGBA master character into an inpainted
obsidian-gel body layer and a crisp eye-rig layer, applies supersampled
volume-preserving non-linear goo deformation (inverse-mapped via OpenCV remap),
and outputs raw 1024x1024 RGBA frames for Idle, Jump, and Landing.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image


@dataclass(frozen=True)
class PoseParams:
    """Deformation and secondary-motion parameters for a single animation frame."""

    sx: float = 1.0
    sy: float = 1.0
    lift_y: float = 0.0          # Upward lift above ground plane (1024px space)
    base_spread: float = 0.0     # Extra horizontal bulge near bottom (squash weight)
    crown_taper: float = 0.0     # Top narrowing (+ = teardrop upward, - = flat dome)
    air_round: float = 0.0       # Bottom rounding when airborne (0 = flat floor, 1 = rounded drop)
    lean_x: float = 0.0          # Horizontal shear toward right (+ = lean forward/right)
    eye_dx: float = 0.0          # Secondary eye offset X (1024px space)
    eye_dy: float = 0.0          # Secondary eye offset Y (+ = lower)
    eye_sx: float = 1.0          # Subtle eye width multiplier
    eye_sy: float = 1.0          # Subtle eye height multiplier
    eye_tilt_deg: float = 0.0    # Subtle pitch angle (+ = counter-clockwise / looking up-right)


def extract_body_and_eyes(master_path: Path) -> Tuple[np.ndarray, np.ndarray, Tuple[int, int, int, int], Tuple[float, float]]:
    """Load 1024x1024 master RGBA and split into seamless body layer and eye layer."""
    rgba = np.array(Image.open(master_path).convert("RGBA"))
    alpha = rgba[:, :, 3]
    ys, xs = np.where(alpha > 10)
    bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))

    # Segment the two white eye components in the lower-right face zone
    lum = rgba[:, :, :3].mean(axis=2)
    bright = ((lum > 185) & (alpha > 200)).astype(np.uint8)
    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(bright, connectivity=8)

    eye_core = np.zeros_like(alpha, dtype=np.uint8)
    for idx in range(1, n_lbl):
        x, y, w, h, area = stats[idx]
        if area > 200 and y > 550 and x > 500:
            eye_core[labels == idx] = 255

    # Build smooth anti-aliased eye mask in a 4px ring around eye_core
    kernel = np.ones((3, 3), np.uint8)
    eye_dil = cv2.dilate(eye_core, kernel, iterations=2) > 0
    eye_ero = cv2.erode(eye_core, kernel, iterations=1) > 0
    ring = eye_dil & (~eye_ero)

    eye_alpha = np.where(eye_core > 0, 255.0, 0.0).astype(np.float32)
    ring_alpha = np.clip((lum - 38.0) / 170.0, 0.0, 1.0) * 255.0
    eye_alpha[ring] = ring_alpha[ring]
    eye_alpha[eye_ero] = 255.0

    # Eye pivot center
    eys, exs = np.where(eye_alpha > 128)
    eye_center = (float(exs.mean()), float(eys.mean()))

    eye_layer = np.zeros_like(rgba)
    eye_layer[:, :, :3] = 255
    eye_layer[:, :, 3] = np.clip(eye_alpha, 0, 255).astype(np.uint8)

    # Cleanly inpaint eye holes on body layer
    inpaint_mask = cv2.dilate((eye_alpha > 20).astype(np.uint8) * 255, kernel, iterations=2)
    body_rgb = cv2.inpaint(rgba[:, :, :3], inpaint_mask, inpaintRadius=14, flags=cv2.INPAINT_TELEA)
    body_rgb = cv2.GaussianBlur(body_rgb, (5, 5), 0)
    # Restore original pixels outside inpaint mask so zero detail is softened
    body_final_rgb = rgba[:, :, :3].copy()
    mask_bool = inpaint_mask > 0
    body_final_rgb[mask_bool] = body_rgb[mask_bool]

    body_layer = np.dstack([body_final_rgb, alpha])
    return body_layer, eye_layer, bbox, eye_center


def deform_frame(
    body_layer: np.ndarray,
    eye_layer: np.ndarray,
    bbox: Tuple[int, int, int, int],
    eye_center: Tuple[float, float],
    pose: PoseParams,
    ground_y: float = 895.0,
    cx: float = 512.0,
    base_scale: float = 0.85,
) -> Image.Image:
    """Apply smooth non-linear inverse-mapped squash-and-stretch to body and rig eyes."""
    h_img, w_img = body_layer.shape[:2]
    x0, y0, x1, y1 = bbox
    body_h = float(y1 - y0) * base_scale
    body_w = float(x1 - x0) * base_scale

    yy, xx = np.mgrid[0:h_img, 0:w_img].astype(np.float32)

    # Current deformed ground line
    cur_bottom = ground_y - pose.lift_y
    # Normalized vertical coordinate u_y in [0 (bottom) .. 1 (top)] in deformed space
    deformed_h = body_h * pose.sy
    u_y = np.clip((cur_bottom - yy) / max(deformed_h, 1.0), -0.25, 1.35)
    u_clamped = np.clip(u_y, 0.0, 1.0)

    # Vertical inverse map: map deformed y -> source y
    # Subtle airborne bottom rounding pulls center-bottom slightly down when airborne
    dx_norm = (xx - cx) / max(0.5 * body_w * pose.sx, 1.0)
    air_droop = pose.air_round * 22.0 * (1.0 - u_clamped) ** 2 * np.exp(-1.6 * dx_norm ** 2)
    src_y = ground_y - ((cur_bottom + air_droop - yy) / max(pose.sy * base_scale, 0.1))

    # Horizontal non-linear width profile along height
    spread_curve = 1.0 + pose.base_spread * ((1.0 - u_clamped) ** 1.8) - pose.crown_taper * (u_clamped ** 1.3)
    if pose.air_round > 0.0:
        spread_curve = spread_curve * (1.0 - 0.14 * pose.air_round * ((1.0 - u_clamped) ** 2.2))

    local_sx = base_scale * pose.sx * np.maximum(spread_curve, 0.45)
    shear_offset = pose.lean_x * u_clamped
    src_x = cx + (xx - cx - shear_offset) / local_sx

    # Inverse-map body with high-quality cubic interpolation (premultiplied alpha to prevent edge dark-halos)
    b_f = body_layer.astype(np.float32)
    a_f = b_f[:, :, 3:4] / 255.0
    premul = np.concatenate([b_f[:, :, :3] * a_f, b_f[:, :, 3:4]], axis=2)

    warped_premul = cv2.remap(
        premul,
        src_x.astype(np.float32),
        src_y.astype(np.float32),
        interpolation=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0),
    )

    wa = np.clip(warped_premul[:, :, 3:4], 0.0, 255.0)
    w_rgb = np.zeros_like(warped_premul[:, :, :3])
    nz = wa[:, :, 0] > 1.0
    w_rgb[nz] = np.clip(warped_premul[:, :, :3][nz] / (wa[nz] / 255.0), 0.0, 255.0)
    warped_body = np.concatenate([w_rgb, wa], axis=2).astype(np.uint8)

    # Compute where the eye anchor point moves under the body warp (forward approximation)
    ecx, ecy = eye_center
    u_eye = max(0.0, min(1.0, (ground_y - ecy) * base_scale / body_h))
    eye_spread = 1.0 + pose.base_spread * ((1.0 - u_eye) ** 1.8) - pose.crown_taper * (u_eye ** 1.3)
    # Pull eyes smoothly inward toward center when body narrows (sx < 1.0, crown tapers, or airborne rounding tucks bottom corners)
    narrow_pull = min(0.0, (pose.sx - 1.0)) * 230.0 - max(0.0, pose.crown_taper) * 100.0 - pose.air_round * 28.0
    target_ecx = cx + (ecx - cx) * (base_scale * pose.sx * eye_spread) + pose.lean_x * u_eye * 0.35 + narrow_pull + pose.eye_dx
    target_ecy = cur_bottom - (ground_y - ecy) * (base_scale * pose.sy) + pose.eye_dy

    # Transform eyes cleanly around their center (preserving exact eye geometry & spacing!)
    rad = math.radians(-pose.eye_tilt_deg)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    # Dampened eye scale follows body deformation enough to stay inside body without losing identity
    eff_eye_sx = pose.eye_sx * (0.65 + 0.35 * pose.sx)
    eff_eye_sy = pose.eye_sy * (0.65 + 0.35 * pose.sy)
    esx = base_scale * eff_eye_sx
    esy = base_scale * eff_eye_sy
    a00 = cos_a * esx
    a01 = -sin_a * esy
    a10 = sin_a * esx
    a11 = cos_a * esy
    tx = target_ecx - (a00 * ecx + a01 * ecy)
    ty = target_ecy - (a10 * ecx + a11 * ecy)
    M_eye = np.array([[a00, a01, tx], [a10, a11, ty]], dtype=np.float32)

    warped_eyes = cv2.warpAffine(
        eye_layer,
        M_eye,
        (w_img, h_img),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0),
    )

    # Hard-clip eyes strictly inside the deformed body's interior (preserving dark outer contour)
    body_interior = cv2.erode((warped_body[:, :, 3] > 235).astype(np.uint8), np.ones((15, 15), np.uint8), iterations=1)
    interior_soft = cv2.GaussianBlur(body_interior.astype(np.float32), (5, 5), 0)
    warped_eyes[:, :, 3] = np.clip(warped_eyes[:, :, 3].astype(np.float32) * interior_soft, 0, 255).astype(np.uint8)

    body_pil = Image.fromarray(warped_body, "RGBA")
    eyes_pil = Image.fromarray(warped_eyes, "RGBA")
    body_pil.alpha_composite(eyes_pil)
    return body_pil


def build_animation_specs() -> Dict[str, List[PoseParams]]:
    """Define frame-by-frame squash-and-stretch pose curves for all mandatory animations."""
    # A. IDLE (6 frames, smooth sinusoidal breathing loop returning cleanly to frame 0)
    idle_frames = [
        PoseParams(sx=1.000, sy=1.000, base_spread=0.00, crown_taper=0.00, eye_dy=0.0),
        PoseParams(sx=1.028, sy=0.962, base_spread=0.02, crown_taper=-0.01, eye_dy=3.0, eye_sx=1.01, eye_sy=0.98),
        PoseParams(sx=1.045, sy=0.938, base_spread=0.04, crown_taper=-0.02, eye_dy=6.0, eye_sx=1.02, eye_sy=0.96),
        PoseParams(sx=1.012, sy=0.982, base_spread=0.01, crown_taper=0.00, eye_dy=2.0, eye_sx=1.00, eye_sy=0.99),
        PoseParams(sx=0.972, sy=1.042, base_spread=-0.01, crown_taper=0.02, eye_dy=-4.0, eye_sx=0.99, eye_sy=1.02),
        PoseParams(sx=0.985, sy=1.022, base_spread=0.00, crown_taper=0.01, eye_dy=-2.0, eye_sx=1.00, eye_sy=1.01),
    ]

    # B. JUMP (8 frames: anticipation -> deep coil -> explosive launch -> ascent -> apex float -> pre-fall)
    jump_frames = [
        PoseParams(sx=1.00, sy=1.00, lift_y=0.0, base_spread=0.00, crown_taper=0.00, eye_dy=0.0),
        PoseParams(sx=1.10, sy=0.86, lift_y=0.0, base_spread=0.08, crown_taper=-0.03, lean_x=-6.0, eye_dy=8.0, eye_sx=1.03, eye_sy=0.92, eye_tilt_deg=-2.0),
        PoseParams(sx=1.18, sy=0.76, lift_y=0.0, base_spread=0.14, crown_taper=-0.05, lean_x=-10.0, eye_dy=14.0, eye_sx=1.05, eye_sy=0.88, eye_tilt_deg=-4.0),
        PoseParams(sx=0.82, sy=1.26, lift_y=28.0, base_spread=-0.06, crown_taper=0.14, air_round=0.45, lean_x=18.0, eye_dx=6.0, eye_dy=-12.0, eye_sx=0.95, eye_sy=1.06, eye_tilt_deg=5.0),
        PoseParams(sx=0.86, sy=1.20, lift_y=105.0, base_spread=-0.08, crown_taper=0.11, air_round=0.85, lean_x=14.0, eye_dx=4.0, eye_dy=-8.0, eye_sx=0.97, eye_sy=1.04, eye_tilt_deg=4.0),
        PoseParams(sx=0.93, sy=1.09, lift_y=165.0, base_spread=-0.05, crown_taper=0.05, air_round=0.95, lean_x=8.0, eye_dx=-6.0, eye_dy=-3.0, eye_sx=0.99, eye_sy=1.02, eye_tilt_deg=1.5),
        PoseParams(sx=0.98, sy=1.02, lift_y=188.0, base_spread=-0.03, crown_taper=0.01, air_round=1.00, lean_x=4.0, eye_dx=-10.0, eye_dy=0.0, eye_sx=1.00, eye_sy=1.00, eye_tilt_deg=0.0),
        PoseParams(sx=0.92, sy=1.10, lift_y=148.0, base_spread=-0.02, crown_taper=-0.02, air_round=0.90, lean_x=8.0, eye_dx=-6.0, eye_dy=6.0, eye_sx=0.98, eye_sy=1.02, eye_tilt_deg=-3.5),
    ]

    # C. LANDING (7 frames: descending approach -> impact -> peak pancake squash -> elastic overshoot -> mini-squash -> settle -> idle 0)
    landing_frames = [
        PoseParams(sx=0.89, sy=1.15, lift_y=64.0, base_spread=0.02, crown_taper=0.04, air_round=0.75, lean_x=10.0, eye_dx=3.0, eye_dy=8.0, eye_sx=0.97, eye_sy=1.03, eye_tilt_deg=-4.0),
        PoseParams(sx=1.08, sy=0.88, lift_y=0.0, base_spread=0.10, crown_taper=-0.02, air_round=0.0, lean_x=6.0, eye_dy=10.0, eye_sx=1.03, eye_sy=0.93, eye_tilt_deg=-2.5),
        PoseParams(sx=1.22, sy=0.69, lift_y=0.0, base_spread=0.18, crown_taper=-0.06, air_round=0.0, lean_x=2.0, eye_dy=18.0, eye_sx=1.06, eye_sy=0.85, eye_tilt_deg=-1.5),
        PoseParams(sx=0.92, sy=1.11, lift_y=0.0, base_spread=-0.03, crown_taper=0.06, air_round=0.0, lean_x=-2.0, eye_dy=-8.0, eye_sx=0.97, eye_sy=1.04, eye_tilt_deg=2.0),
        PoseParams(sx=1.07, sy=0.91, lift_y=0.0, base_spread=0.05, crown_taper=-0.02, air_round=0.0, lean_x=0.0, eye_dy=6.0, eye_sx=1.02, eye_sy=0.96, eye_tilt_deg=0.0),
        PoseParams(sx=0.98, sy=1.03, lift_y=0.0, base_spread=0.00, crown_taper=0.01, air_round=0.0, lean_x=0.0, eye_dy=-2.0, eye_sx=1.00, eye_sy=1.01, eye_tilt_deg=0.0),
        PoseParams(sx=1.00, sy=1.00, lift_y=0.0, base_spread=0.00, crown_taper=0.00, air_round=0.0, lean_x=0.0, eye_dy=0.0, eye_sx=1.00, eye_sy=1.00, eye_tilt_deg=0.0),
    ]

    return {
        "idle": idle_frames,
        "jump": jump_frames,
        "landing": landing_frames,
    }


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    master_path = root / "character" / "refined_character.png"
    body_layer, eye_layer, bbox, eye_center = extract_body_and_eyes(master_path)
    specs = build_animation_specs()

    for anim_name, poses in specs.items():
        raw_dir = root / "animations" / anim_name / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        for i, pose in enumerate(poses):
            frame = deform_frame(body_layer, eye_layer, bbox, eye_center, pose)
            out_path = raw_dir / f"{anim_name}_{i:02d}.png"
            frame.save(out_path, "PNG")
        print(f"Rendered {len(poses)} raw frames -> {raw_dir}")


if __name__ == "__main__":
    main()
