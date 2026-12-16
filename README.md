# QuadB Tech — 2D Slime Character & Sprite Animation Assignment

A production-quality 2D obsidian slime character refinement, squash-and-stretch animation suite, reproducible Python/Pillow asset pipeline, and interactive HTML/JS sprite-strip previewer built for the QuadB Tech game art & engineering assessment.

---

## Final Deliverables Checklist

- [x] **Phase 1: Assignment Analysis & Production Plan**
  - [x] Extracted and analyzed PDF reference (`815×657` gameplay capture, slime `136×84 px`, `1.62:1` W:H)
  - [x] Strict constraints mapped and production plan approved
- [x] **Phase 2: Character Refinement & Master Reference**
  - [x] Untouched reference preserved ([reference/original_reference.png](reference/original_reference.png))
  - [x] Three design candidates generated & compared ([character/candidates/](character/candidates/))
  - [x] Approved high-res master character saved ([character/refined_character.png](character/refined_character.png), `1024×1024` RGBA)
  - [x] Original vs. Refined comparison with one-line rationales ([character/character_comparison.png](character/character_comparison.png))
  - [x] Master design sheet with colour palette, silhouette & `64×64` / `48×48` readability check ([character/design_sheet.png](character/design_sheet.png))
- [x] **Phase 3: Animation Production**
  - [x] Idle (6 frames, seamless loop)
  - [x] Jump (8 frames, anticipation coil -> launch stretch -> airborne arc -> pre-fall tuck)
  - [x] Landing (7 frames, descending approach -> impact -> pancake squash -> elastic rebound -> Idle `0` settle)
  - [x] Optional Expressions (4 frames: Neutral, Happy, Surprised, Angry)
- [x] **Phase 4: Reproducible Python Asset Pipeline (`tools/`)**
  - [x] `render_animations.py`, `render_expressions.py`, `process_frames.py`, `generate_spritesheets.py`, `preview_animation.py`, `qa_validate.py`
- [x] **Phase 5: Engine-Ready Sprite Strips & Previews**
  - [x] Transparent horizontal RGBA PNG strips ([spritesheets/](spritesheets/)) + [metadata.json](spritesheets/metadata.json)
  - [x] Animated GIF previews (`idle.gif`, `jump.gif`, `landing.gif`) + [previews/contact_sheet.png](previews/contact_sheet.png)
- [x] **Phase 6: Interactive HTML/CSS/JS Animation Previewer**
  - [x] Play/pause, animation switcher, speed multiplier, frame scrubber, backdrop switcher, `64×64` & `48×48` live previews ([viewer/index.html](viewer/index.html))
- [x] **Phase 7: Visual, Animation & Technical QA**
  - [x] Verified bit-for-bit strip-to-frame integrity, clean RGBA transparency, zero clipping, `landing_06 == idle_00`
- [x] **Phase 8: Documentation**
  - [x] [README.md](README.md), [documentation/design_decisions.md](documentation/design_decisions.md), [documentation/asset_specifications.md](documentation/asset_specifications.md)

---

## 1. Project Overview

This project refines QuadB's dark slime concept into an engine-ready 2D character asset and squash-and-stretch animation package. The character retains its iconic low-slung rounded silhouette, deep obsidian colour family, and mischievous 3/4 pure-white wedge eyes while adding volumetric gel depth, wet specular highlights, and cool perimeter rim separation so it reads cleanly on dark floors and at small gameplay sizes (`48×48` and `64×64`).

## 2. Design Objectives

1. **Identity Fidelity:** Keep the `~1.6:1` rounded dome silhouette, dark charcoal-obsidian palette, and exact 3/4 white angular eye geometry/spacing with zero pupils or mouth.
2. **Small-Size Readability:** Ensure crisp silhouette separation against both `#080A0F` dark terrain and `#394C76` slate backdrops down to `48×48 px`.
3. **Convincing Squash-and-Stretch:** Express soft, bouncy, elastic slime physics without eye distortion, flickering, or frame-to-frame proportion drift.
4. **Reproducible Pipeline:** Automate validation, `256×256` RGBA normalization, horizontal sprite-strip packing, GIF previews, and QA checks in Python.

## 3. Original vs. Refined Comparison & Improvements

See the full annotated visual comparison in [character/character_comparison.png](character/character_comparison.png) and master breakdown in [character/design_sheet.png](character/design_sheet.png).

| Aspect | Original Reference | Refined Master (`refined_character.png`) | One-Line Reason |
| :--- | :--- | :--- | :--- |
| **Silhouette & Proportions** | Low rounded blob (`136×84 px`, `1.62:1`) | Clean `768×480 px` dome (`1.60:1`) inside `1024×1024` | Preserves original weight and profile while smoothing contour curves. |
| **Edge Contrast** | Bottom edge merges into `#000000` floor | Crisp `#080A0F` contour + cool `#566582` rim bounce | Separates cleanly from dark floors without changing the obsidian body hue. |
| **Shading & Materiality** | Flat airbrushed grey-black gradient | Volumetric dark-slate gel (`#0D1017` → `#2D3648`) | Conveys thick, semi-translucent jelly volume instead of flat shading. |
| **Specular Gloss** | No clear surface highlight | Crisp upper-left `#DCE6F7` wet crown highlights | Establishes a consistent 45° key light and wet slime surface sheen. |
| **Internal Detail** | Plain interior | 3 subtle dark-slate micro-bubbles | Adds depth at full resolution while vanishing cleanly at `48×48` px. |
| **Facial Identity** | 3/4 pure-white angular wedge eyes | Identical `#FFFFFF` wedge geometry & spacing | Preserves the exact mischievous/determined expression across all frames. |

## 4. Animation Descriptions, Frame Counts & Dimensions

All frames are normalized on a `256 × 256 px` 32-bit RGBA canvas with a shared bottom-center ground pivot at `(128, 224)` (`normalized: [0.5, 0.875]`).

| Animation | Frames | Strip Dimensions | Base FPS | Loop | Motion Summary |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Idle** (`spritesheets/idle.png`) | `6` | `1536 × 256 px` | `10` | Yes | Gentle sinusoidal breathing (`-6%` settle to `+4%` crown rise) returning seamlessly to frame `0`. |
| **Jump** (`spritesheets/jump.png`) | `8` | `2048 × 256 px` | `12` | No | Anticipation coil (`-24% H`), explosive teardrop launch (`+26% H`), airborne rounding/apex float, and pre-fall tuck. |
| **Landing** (`spritesheets/landing.png`) | `7` | `1792 × 256 px` | `14` | No | Descending stretch, floor contact, wide pancake impact (`-31% H / +22% W`), elastic rebound overshoot, mini-squash, and exact settle onto `idle_00`. |
| **Expressions** *(Optional)* (`spritesheets/expressions.png`) | `4` | `1024 × 256 px` | `2` | Pose Sheet | `00` Neutral, `01` Happy (curved crescents), `02` Surprised (tall ovals), `03` Angry (steep coiled brow). |

## 5. Export Formats & Folder Structure

- **Master Artwork:** `character/refined_character.png` (`1024×1024` 32-bit RGBA PNG)
- **Individual Frames:** `animations/<name>/<name>_00.png` (`256×256` 32-bit RGBA PNG)
- **Sprite Strips:** `spritesheets/<name>.png` (horizontal RGBA PNG strips) + `spritesheets/metadata.json`
- **Previews:** `previews/idle.gif`, `previews/jump.gif`, `previews/landing.gif`, `previews/contact_sheet.png`

## 6. Technical Implementation

To guarantee zero eye flicker or proportion drift during extreme squash-and-stretch, `tools/render_animations.py` separates `character/refined_character.png` into an inpainted obsidian-gel body layer and an isolated `#FFFFFF` eye-rig layer at `1024×1024` supersampled resolution. Each frame applies smooth cubic inverse-mapped lattice deformation (`cv2.remap` with premultiplied alpha) for basal floor spread, crown taper, and airborne corner rounding, while the eye rig tracks the face anchor with dampened scale and inward contour-margin safety clamping before downsampling cleanly to `256×256` via `tools/process_frames.py`.

To reproduce the full build from raw frames to QA validation:

```bash
python tools/render_animations.py
python tools/render_expressions.py
python tools/process_frames.py --animations idle jump landing expressions
python tools/generate_spritesheets.py
python tools/preview_animation.py
python tools/qa_validate.py
```

See [documentation/design_decisions.md](documentation/design_decisions.md) and [documentation/asset_specifications.md](documentation/asset_specifications.md) for full technical notes.

## 7. How to Preview the Animations

### Interactive HTML/JS Previewer (Recommended)
Run a local static server from the `quadb-slime-assignment/` folder and open the viewer in any browser:

```bash
python -m http.server 8000
```

Then open `http://localhost:8000/viewer/` (or open `viewer/index.html` directly; built-in metadata fallback also works over `file://`).

Controls include:
- **Animation Tabs:** Switch between `Idle`, `Jump`, `Landing`, and `Expressions`
- **Transport & Speed:** Play/Pause, Step Prev/Next, Restart, Frame Scrubber, and `0.25×`–`2.00×` speed slider
- **Backdrop & Guides:** Test against Game Slate + Floor, Dark Floor (`#080A0F`), Light Canvas (`#F2F5FA`), or Alpha Checkerboard, plus toggle `(128, 224)` pivot guides and view live `64×64` / `48×48` in-game scale previews.

### Static Previews
- Animated GIFs: [previews/idle.gif](previews/idle.gif), [previews/jump.gif](previews/jump.gif), [previews/landing.gif](previews/landing.gif)
- All-frames QA grid: [previews/contact_sheet.png](previews/contact_sheet.png)
