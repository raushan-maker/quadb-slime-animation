# Asset Specifications — QuadB Obsidian Slime

## 1. Master Character Assets

| Asset | Resolution | Format | Notes |
| :--- | :--- | :--- | :--- |
| `reference/original_reference.png` | `815 × 657` | RGBA PNG | Untouched original reference extracted from assignment PDF |
| `character/refined_character.png` | `1024 × 1024` | RGBA PNG | Master character (`768 × 480` sprite bounds, ground-aligned at `y = 896`) |
| `character/character_comparison.png` | `1400 × 980` | RGB PNG | Side-by-side Original vs. Refined comparison + 3 candidates |
| `character/design_sheet.png` | `1400 × 1000` | RGB PNG | Anchor guides, palette hex swatches, silhouette & `64×64` / `48×48` checks |

## 2. Game-Ready Sprite Strips (`spritesheets/`)

- **Frame Cell Size:** `256 × 256 px`
- **Format:** 32-bit RGBA PNG (transparent background, zero fringe/halo)
- **Packing Layout:** Horizontal strip, left-to-right sequential frames (`x = frame_index * 256`)
- **Pivot / Anchor:** Bottom-center `(128, 224)` (`normalized: [0.5, 0.875]`)
- **Metadata File:** `spritesheets/metadata.json`

| Animation | File | Frames | Sheet Dimensions | Recommended FPS | Loop |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Idle** | `spritesheets/idle.png` | `6` | `1536 × 256` | `10 FPS` | Yes |
| **Jump** | `spritesheets/jump.png` | `8` | `2048 × 256` | `12 FPS` | No (One-shot) |
| **Landing** | `spritesheets/landing.png` | `7` | `1792 × 256` | `14 FPS` | No (Settles to Idle `0`) |
| **Expressions** *(Optional)* | `spritesheets/expressions.png` | `4` | `1024 × 256` | Static / Pose lookup | Pose Sheet (`Neutral`, `Happy`, `Surprised`, `Angry`) |

## 3. Reproducible Python Pipeline (`tools/`)

1. `python tools/render_animations.py` — Renders `1024×1024` RGBA frames for `idle`, `jump`, and `landing` into `animations/<anim>/raw/`.
2. `python tools/render_expressions.py` — Renders `1024×1024` RGBA frames for optional `expressions` (`neutral`, `happy`, `surprised`, `angry`).
3. `python tools/process_frames.py --animations idle jump landing expressions` — Cleans disconnected artifacts, checks edge clipping, normalizes onto `256×256` RGBA frames (`animations/<anim>/`), and writes `animations/frame_manifest.json`.
4. `python tools/generate_spritesheets.py` — Packs horizontal PNG strips into `spritesheets/` and writes `spritesheets/metadata.json`.
5. `python tools/preview_animation.py` — Exports `previews/*.gif` and `previews/contact_sheet.png`.
6. `python tools/qa_validate.py` — Verifies file integrity, RGBA transparency, strip-to-frame pixel equality, and `landing_06 == idle_00` continuity.

