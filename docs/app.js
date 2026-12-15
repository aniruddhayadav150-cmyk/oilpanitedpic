const canvas = document.querySelector("#portrait");
const ctx = canvas.getContext("2d");
const pauseButton = document.querySelector("#pause");
const restartButton = document.querySelector("#restart");
const zoomButton = document.querySelector("#zoom");
const saveButton = document.querySelector("#save");
const downloadHdButton = document.querySelector("#download-hd");

const source = new Image();
source.src = "closeup-enhanced.png";

let displayWidth = 0;
let displayHeight = 0;
let imageRect = null;
let paused = false;
let paintingDone = false;
let zoomEnabled = false;
let zoomLevel = 1;
let passIndex = 0;
let queue = [];
let finalDetailApplied = false;
let cursor = { x: 0, y: 0 };
let animationFrame = 0;

const passes = [
  { step: 32, length: 34, width: 18, alpha: 0.58, count: 12 },
  { step: 20, length: 24, width: 12, alpha: 0.68, count: 16 },
  { step: 12, length: 16, width: 7, alpha: 0.78, count: 20 },
  { step: 7, length: 10, width: 4, alpha: 0.88, count: 24 },
  { step: 4, length: 6, width: 2, alpha: 0.95, count: 28 },
];

function fitImage() {
  const scale = Math.min(displayWidth / source.naturalWidth, displayHeight / source.naturalHeight);
  const width = source.naturalWidth * scale;
  const height = source.naturalHeight * scale;
  imageRect = {
    x: (displayWidth - width) / 2,
    y: (displayHeight - height) / 2,
    width,
    height,
  };
}

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  displayWidth = window.innerWidth;
  displayHeight = window.innerHeight;
  canvas.width = Math.round(displayWidth * dpr);
  canvas.height = Math.round(displayHeight * dpr);
  canvas.style.width = `${displayWidth}px`;
  canvas.style.height = `${displayHeight}px`;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  fitImage();
  restart();
}

function makeQueue(step) {
  const points = [];
  for (let y = step / 2; y < imageRect.height; y += step) {
    for (let x = step / 2; x < imageRect.width; x += step) {
      const jitter = step * 0.28;
      points.push({
        x: Math.max(0, Math.min(imageRect.width - 1, x + gaussian(0, jitter))),
        y: Math.max(0, Math.min(imageRect.height - 1, y + gaussian(0, jitter))),
      });
    }
  }
  for (let i = points.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [points[i], points[j]] = [points[j], points[i]];
  }
  return points;
}

function gaussian(mean, deviation) {
  const u = 1 - Math.random();
  const v = 1 - Math.random();
  return mean + deviation * Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}

function restart() {
  if (!source.complete || !source.naturalWidth) return;
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = "#140f10";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.restore();
  ctx.fillStyle = "#140f10";
  ctx.fillRect(0, 0, displayWidth, displayHeight);
  ctx.save();
  ctx.globalAlpha = 0.28;
  ctx.drawImage(source, imageRect.x, imageRect.y, imageRect.width, imageRect.height);
  ctx.restore();
  passIndex = 0;
  queue = makeQueue(passes[0].step);
  paintingDone = false;
  finalDetailApplied = false;
  paused = false;
  zoomEnabled = false;
  zoomLevel = 1;
  zoomButton.textContent = "Close-up";
  pauseButton.textContent = "Pause";
}

function sampleColor(x, y) {
  const sampleCanvas = restart.sampleCanvas;
  const sx = Math.floor((x / imageRect.width) * source.naturalWidth);
  const sy = Math.floor((y / imageRect.height) * source.naturalHeight);
  const data = sampleCanvas.ctx.getImageData(
    Math.max(0, Math.min(source.naturalWidth - 1, sx)),
    Math.max(0, Math.min(source.naturalHeight - 1, sy)),
    1,
    1,
  ).data;
  return `rgba(${data[0]}, ${data[1]}, ${data[2]},`;
}

function drawStroke(point, pass) {
  const x = imageRect.x + point.x;
  const y = imageRect.y + point.y;
  const rx = Math.max(0, Math.min(source.naturalWidth - 1, Math.floor(point.x / imageRect.width * source.naturalWidth)));
  const ry = Math.max(0, Math.min(source.naturalHeight - 1, Math.floor(point.y / imageRect.height * source.naturalHeight)));
  const pixel = restart.sampleCanvas.ctx.getImageData(rx, ry, 1, 1).data;
  const angle = -0.3 + (Math.random() - 0.5) * 0.36;
  const length = pass.length * (0.85 + Math.random() * 0.3);
  const bend = length * (0.08 + Math.random() * 0.14) * (Math.random() < 0.5 ? -1 : 1);

  ctx.beginPath();
  ctx.moveTo(x - Math.cos(angle) * length / 2, y - Math.sin(angle) * length / 2);
  ctx.quadraticCurveTo(
    x + Math.cos(angle + Math.PI / 2) * bend,
    y + Math.sin(angle + Math.PI / 2) * bend,
    x + Math.cos(angle) * length / 2,
    y + Math.sin(angle) * length / 2,
  );
  ctx.lineCap = "round";
  ctx.lineWidth = pass.width;
  ctx.strokeStyle = `rgba(${pixel[0]}, ${pixel[1]}, ${pixel[2]}, ${pass.alpha})`;
  ctx.stroke();
}

function getEyePositions() {
  return [
    { x: imageRect.x + imageRect.width * 0.435, y: imageRect.y + imageRect.height * 0.465 },
    { x: imageRect.x + imageRect.width * 0.565, y: imageRect.y + imageRect.height * 0.45 },
  ];
}

function drawEyes() {
  for (const eye of getEyePositions()) {
    const dx = cursor.x - eye.x;
    const dy = cursor.y - eye.y;
    const distance = Math.hypot(dx, dy);
    const scale = distance > 1 ? Math.min(distance / 180, 1) : 0;
    const ux = distance > 1 ? dx / distance : 0;
    const uy = distance > 1 ? dy / distance : 0;
    const px = eye.x + ux * 3.2 * scale;
    const py = eye.y + uy * 3.2 * scale;

    ctx.beginPath();
    ctx.arc(px, py, 7.5, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(48, 26, 18, 0.72)";
    ctx.fill();
    ctx.beginPath();
    ctx.arc(px, py, 3, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(16, 11, 11, 0.92)";
    ctx.fill();
  }
}

function animate() {
  if (!paused && queue.length) {
    const pass = passes[passIndex];
    for (let i = 0; i < pass.count; i += 1) {
      if (!queue.length) break;
      drawStroke(queue.pop(), pass);
    }
  }

  if (!paused && !queue.length && passIndex < passes.length - 1) {
    passIndex += 1;
    queue = makeQueue(passes[passIndex].step);
  } else if (!paused && !queue.length && passIndex === passes.length - 1) {
    paintingDone = true;
  }

  if (paintingDone && !finalDetailApplied) {
    ctx.save();
    ctx.globalAlpha = 0.68;
    ctx.drawImage(source, imageRect.x, imageRect.y, imageRect.width, imageRect.height);
    ctx.restore();
    finalDetailApplied = true;
  }

  zoomLevel += ((zoomEnabled ? 2.15 : 1) - zoomLevel) * 0.055;
  if (paintingDone && zoomLevel > 1.05) drawEyes();
  animationFrame = requestAnimationFrame(animate);
}

source.onload = () => {
  const sampleCanvas = document.createElement("canvas");
  sampleCanvas.width = source.naturalWidth;
  sampleCanvas.height = source.naturalHeight;
  const sampleCtx = sampleCanvas.getContext("2d", { willReadFrequently: true });
  sampleCtx.drawImage(source, 0, 0);
  restart.sampleCanvas = { canvas: sampleCanvas, ctx: sampleCtx };
  resize();
  cancelAnimationFrame(animationFrame);
  animate();
};

window.addEventListener("resize", resize);
window.addEventListener("pointermove", (event) => {
  cursor.x = event.clientX;
  cursor.y = event.clientY;
});

pauseButton.addEventListener("click", () => {
  paused = !paused;
  pauseButton.textContent = paused ? "Resume" : "Pause";
});

restartButton.addEventListener("click", restart);

zoomButton.addEventListener("click", () => {
  zoomEnabled = !zoomEnabled;
  zoomButton.textContent = zoomEnabled ? "Reset zoom" : "Close-up";
  canvas.style.transform = zoomEnabled ? "scale(2.15)" : "scale(1)";
});

saveButton.addEventListener("click", () => {
  const link = document.createElement("a");
  link.download = "painted-output.png";
  link.href = canvas.toDataURL("image/png");
  link.click();
});

downloadHdButton.addEventListener("click", () => {
  const link = document.createElement("a");
  link.download = "portrait-enhanced-2x.png";
  link.href = source.src;
  link.click();
});
