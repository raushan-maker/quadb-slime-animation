# Design Decisions — QuadB Obsidian Slime

## 1. Reference Analysis & Strict Identity Constraints

From the assignment PDF and the extracted gameplay screenshot (`reference/original_reference.png`, `815×657` total image, slime `136×84 px` above floor, `1.62:1` width-to-height ratio):

- **Preserved Silhouette:** A low-slung, rounded, gently asymmetrical gooey dome resting flush on the ground line. The refined master maintains a `1.60:1` resting width-to-height ratio (`768×480 px` within the `1024×1024` master canvas).
- **Preserved Colour Family:** Deep obsidian / charcoal-black (`#0D1017` core shadow to `#1A1F2B` midtone and `#2D3648` lit upper dome), strictly avoiding bright hue swaps.
- **Preserved Face Geometry & Spacing:** Pure white (`#FFFFFF`) inward-tilted angular wedge eyes with no pupils and no mouth, positioned in the lower-right 3/4 quadrant with foreshortening on the far (viewer-right) eye to retain the mischievous/determined personality.

## 2. Candidate Exploration & Selection

Three distinct artistic directions were generated and compared against the original reference (`character/character_comparison.png`):

1. **Candidate A — Cel-Shaded Gloss (`character/candidates/candidate_a_cel.png`):** Crisp cel shading bands and bold specular shine. Very legible at `48×48`, though stepped shading felt slightly less soft and gooey than volumetric gel.
2. **Candidate B — Volumetric Semi-Translucent Gel (`character/candidates/candidate_b_volumetric.png`):** **Selected.** Achieved the best balance of soft jelly depth, clean cool-slate rim separation against dark `#080A0F` floors, sharp pupil-free white eyes without halo blur, and subtle internal micro-bubbles.
3. **Candidate C — Vector-Painterly (`character/candidates/candidate_c_painterly.png`):** Strong outline weight, but a faint glow around the eyes softened edge readability at `48×48`.

## 3. Significant Design Improvements (One-Line Reasons)

- **Rim Separation:** Added a cool slate perimeter bounce (`#566582`) so the dark slime never disappears into black floors or dark scenes.
- **Volumetric Gel Shading:** Replaced flat airbrush gradients with layered obsidian-to-slate depth to convey soft, translucent slime volume.
- **Top-Left Wet Gloss:** Added crisp `#DCE6F7` crown highlights matching a consistent 45° top-left key light.
- **Internal Micro-Bubbles:** Placed three subtle muted internal bubbles to reinforce gel texture at full resolution without cluttering `48×48` readability.
- **Clean Silhouette Contour:** Standardized anti-aliased `#080A0F` edges with zero background halo on dark, slate, or light surfaces.

## 4. Animation Engineering Decisions

- **Independent Eye Rigging + Non-Linear Lattice Deformation:** Rather than generating raw sprites independently (which introduces eye drift, palette flicker, and proportion shifts), the approved `1024×1024` master asset is segmented into an inpainted body layer and an isolated eye-rig layer. Supersampled cubic inverse mapping (`tools/render_animations.py`) drives volume-preserving squash-and-stretch (`sx * sy` balance, basal floor spread on squash, upward teardrop taper on jump launch, airborne corner rounding) while keeping eye geometry, spacing, and `#FFFFFF` clarity locked.
- **Consistent Bottom-Center Pivot `(128, 224)`:** Every `256×256` frame shares the exact ground contact plane at `y = 224`, ensuring zero vertical jitter when switching between Idle, Jump, and Landing.
- **Seamless Transitions:** `idle_00` equals `jump_00` and `landing_06`, allowing state-machine blending without visual pops.

