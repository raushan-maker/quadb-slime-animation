const FALLBACK_METADATA = {
  pivot: { x: 128, y: 224, normalized_x: 0.5, normalized_y: 0.875 },
  animations: {
    idle: {
      label: "Idle (Breathing)",
      spritesheet: "../spritesheets/idle.png",
      fps: 10,
      loop: true,
      frame_width: 256,
      frame_height: 256,
      frame_count: 6,
      sheet_width: 1536,
      sheet_height: 256,
      phaseNames: ["Rest", "Inhale Settle", "Deep Breath", "Elastic Rise", "Crown Peak", "Ease Return"],
    },
    jump: {
      label: "Jump (Launch & Arc)",
      spritesheet: "../spritesheets/jump.png",
      fps: 12,
      loop: false,
      frame_width: 256,
      frame_height: 256,
      frame_count: 8,
      sheet_width: 2048,
      sheet_height: 256,
      phaseNames: ["Start", "Anticipation", "Deep Coil", "Launch Stretch", "Ascent", "Rising Relax", "Apex Float", "Pre-Fall Tuck"],
    },
    landing: {
      label: "Landing (Impact & Recover)",
      spritesheet: "../spritesheets/landing.png",
      fps: 14,
      loop: false,
      frame_width: 256,
      frame_height: 256,
      frame_count: 7,
      sheet_width: 1792,
      sheet_height: 256,
      phaseNames: ["Pre-Contact", "Impact Contact", "Peak Squash", "Elastic Overshoot", "Mini-Squash", "Settle", "Idle Neutral"],
    },
    expressions: {
      label: "Expressions (Optional)",
      spritesheet: "../spritesheets/expressions.png",
      fps: 2,
      loop: true,
      frame_width: 256,
      frame_height: 256,
      frame_count: 4,
      sheet_width: 1024,
      sheet_height: 256,
      phaseNames: ["Neutral", "Happy", "Surprised", "Angry"],
    },
  },
};

const state = {
  metadata: FALLBACK_METADATA,
  currentAnim: "idle",
  frameIndex: 0,
  isPlaying: true,
  speed: 1.0,
  showGuides: true,
  lastTick: 0,
  images: {},
};

const mainCanvas = document.getElementById("mainCanvas");
const mainCtx = mainCanvas.getContext("2d");
const mini64Canvas = document.getElementById("mini64Canvas");
const mini64Ctx = mini64Canvas.getContext("2d");
const mini48Canvas = document.getElementById("mini48Canvas");
const mini48Ctx = mini48Canvas.getContext("2d");

const playPauseBtn = document.getElementById("playPauseBtn");
const prevBtn = document.getElementById("prevBtn");
const nextBtn = document.getElementById("nextBtn");
const resetBtn = document.getElementById("resetBtn");
const speedSlider = document.getElementById("speedSlider");
const frameScrubber = document.getElementById("frameScrubber");
const bgSelect = document.getElementById("bgSelect");
const guidesToggle = document.getElementById("guidesToggle");

function getAnimInfo(name = state.currentAnim) {
  return state.metadata.animations[name];
}

function loadSpriteStrips() {
  const anims = state.metadata.animations;
  Object.entries(anims).forEach(([key, info]) => {
    const img = new Image();
    img.src = info.spritesheet.startsWith("../") ? info.spritesheet : `../${info.spritesheet}`;
    img.onload = () => {
      state.images[key] = img;
      if (key === state.currentAnim) renderFrame();
    };
  });
}

function updateUI() {
  const info = getAnimInfo();
  const phaseNames = info.phaseNames || [];
  const phaseText = phaseNames[state.frameIndex] || `Frame ${state.frameIndex}`;

  document.getElementById("phaseLabel").textContent = `#${String(state.frameIndex).padStart(2, "0")} — ${phaseText}`;
  document.getElementById("frameIndexLabel").textContent = `${state.frameIndex + 1} / ${info.frame_count}`;
  document.getElementById("sheetDimsBadge").textContent = `${info.sheet_width} × ${info.sheet_height}`;
  document.getElementById("metaAnim").textContent = info.label;
  document.getElementById("metaFile").textContent = info.spritesheet.replace(/^\.\.\//, "");
  document.getElementById("metaFrameSize").textContent = `${info.frame_width} × ${info.frame_height} px`;
  document.getElementById("metaSheetSize").textContent = `${info.sheet_width} × ${info.sheet_height} px`;
  document.getElementById("metaCount").textContent = String(info.frame_count);
  document.getElementById("metaFps").textContent = `${info.fps} FPS`;
  document.getElementById("metaLoop").textContent = info.loop ? "Seamless Loop" : "One-Shot (Holds End)";

  const effFps = Math.max(1, Math.round(info.fps * state.speed));
  document.getElementById("speedValue").textContent = `${state.speed.toFixed(2)}×`;
  document.getElementById("effectiveFps").textContent = String(effFps);

  frameScrubber.max = String(info.frame_count - 1);
  frameScrubber.value = String(state.frameIndex);

  const thumb = document.getElementById("stripThumb");
  const expectedSrc = info.spritesheet.startsWith("../") ? info.spritesheet : `../${info.spritesheet}`;
  if (thumb.getAttribute("src") !== expectedSrc) {
    thumb.setAttribute("src", expectedSrc);
  }
}

function drawSpriteTo(ctx, targetW, targetH, drawGuides) {
  const info = getAnimInfo();
  const img = state.images[state.currentAnim];
  ctx.clearRect(0, 0, targetW, targetH);

  // Smooth rendering for non-pixel-art high-craft 2D sprites
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";

  if (drawGuides) {
    const pivotY = Math.round(targetH * (state.metadata.pivot.y / info.frame_height));
    const pivotX = Math.round(targetW * (state.metadata.pivot.x / info.frame_width));
    ctx.save();
    ctx.strokeStyle = "rgba(120, 210, 255, 0.55)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(0, pivotY);
    ctx.lineTo(targetW, pivotY);
    ctx.moveTo(pivotX, 0);
    ctx.lineTo(pivotX, targetH);
    ctx.stroke();

    ctx.fillStyle = "rgba(120, 210, 255, 0.9)";
    ctx.beginPath();
    ctx.arc(pivotX, pivotY, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  if (!img || !img.complete) return;
  const sx = state.frameIndex * info.frame_width;
  ctx.drawImage(
    img,
    sx,
    0,
    info.frame_width,
    info.frame_height,
    0,
    0,
    targetW,
    targetH
  );
}

function renderFrame() {
  drawSpriteTo(mainCtx, mainCanvas.width, mainCanvas.height, state.showGuides);
  drawSpriteTo(mini64Ctx, mini64Canvas.width, mini64Canvas.height, false);
  drawSpriteTo(mini48Ctx, mini48Canvas.width, mini48Canvas.height, false);
  updateUI();
}

function selectAnimation(name) {
  state.currentAnim = name;
  state.frameIndex = 0;
  state.lastTick = performance.now();
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.anim === name);
  });
  if (!state.isPlaying) {
    state.isPlaying = true;
    playPauseBtn.textContent = "Pause";
  }
  renderFrame();
}

function stepFrame(delta) {
  const info = getAnimInfo();
  state.frameIndex = (state.frameIndex + delta + info.frame_count) % info.frame_count;
  renderFrame();
}

function animate(now) {
  if (state.isPlaying) {
    const info = getAnimInfo();
    const interval = 1000 / (info.fps * state.speed);
    if (now - state.lastTick >= interval) {
      state.lastTick = now;
      if (state.frameIndex + 1 < info.frame_count) {
        state.frameIndex += 1;
      } else if (info.loop) {
        state.frameIndex = 0;
      } else {
        // Hold briefly at end of one-shot before replaying automatically for convenient inspection
        if (!state.holdUntil) {
          state.holdUntil = now + 550;
        }
        if (now >= state.holdUntil) {
          state.holdUntil = 0;
          state.frameIndex = 0;
        }
      }
      renderFrame();
    }
  }
  requestAnimationFrame(animate);
}

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    state.holdUntil = 0;
    selectAnimation(btn.dataset.anim);
  });
});

playPauseBtn.addEventListener("click", () => {
  state.isPlaying = !state.isPlaying;
  playPauseBtn.textContent = state.isPlaying ? "Pause" : "Play";
  state.lastTick = performance.now();
});

prevBtn.addEventListener("click", () => {
  state.isPlaying = false;
  playPauseBtn.textContent = "Play";
  stepFrame(-1);
});

nextBtn.addEventListener("click", () => {
  state.isPlaying = false;
  playPauseBtn.textContent = "Play";
  stepFrame(1);
});

resetBtn.addEventListener("click", () => {
  state.frameIndex = 0;
  state.holdUntil = 0;
  state.lastTick = performance.now();
  renderFrame();
});

speedSlider.addEventListener("input", (e) => {
  state.speed = parseFloat(e.target.value);
  updateUI();
});

frameScrubber.addEventListener("input", (e) => {
  state.isPlaying = false;
  playPauseBtn.textContent = "Play";
  state.frameIndex = parseInt(e.target.value, 10);
  renderFrame();
});

bgSelect.addEventListener("change", (e) => {
  const cls = `bg-${e.target.value}`;
  ["mainWrap", "mini64Wrap", "mini48Wrap"].forEach((id) => {
    const el = document.getElementById(id);
    el.classList.remove("bg-game", "bg-dark", "bg-light", "bg-checker");
    el.classList.add(cls);
  });
});

guidesToggle.addEventListener("change", (e) => {
  state.showGuides = e.target.checked;
  renderFrame();
});

async function init() {
  try {
    const res = await fetch("../spritesheets/metadata.json");
    if (res.ok) {
      const json = await res.json();
      Object.entries(json.animations || {}).forEach(([k, v]) => {
        if (state.metadata.animations[k]) {
          state.metadata.animations[k] = { ...state.metadata.animations[k], ...v };
        }
      });
    }
  } catch {
    // Fallback works seamlessly over file:// as well
  }
  loadSpriteStrips();
  renderFrame();
  requestAnimationFrame(animate);
}

init();

