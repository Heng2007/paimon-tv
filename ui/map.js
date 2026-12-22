// The round map: the player and the nearest oculus, chest or other thing chosen on
// the glass, drawn on a canvas.
// Positions are in map units, see paimon/worldmap.py.
const TILE = 256;
const UNITS_PER_PIXEL = { 1: 2, 2: 4 };
const MIN_ZOOM = 0.03, MAX_ZOOM = 3; // screen pixels per map unit
const START_ZOOM = 1.2;              // the closest a refresh zooms in by itself
const PIN = 13;                      // half a pin's width
const EDGE_ROOM = 52;                // keeps the pin clear of the buttons

const map = document.getElementById('map');
const canvas = document.getElementById('map-view');
const message = document.getElementById('map-message');
const undo = document.getElementById('undo');
const targetName = document.getElementById('map-name');
const images = {};      // file name -> Image, or null if there is none
let origin = null;      // set once the map is ready
let view = { x: 0, y: 0, zoom: START_ZOOM }; // what is in the middle
let player = null, layer = null, target = null, // layer: underground or underwater, or null
  lastFound = null, busy = false;
let following = true;   // keep the player in the middle, until the user moves the map
let lost = false;       // the player shown is where they were last seen
let checking = false;   // an automatic refresh is running
let misses = 0;         // automatic refreshes in a row that did not find the player
let spots = null;       // every spot of what was picked, shown once the user zooms; null = not asked yet
let showingAll = false; // the user zoomed
let saying = [''];      // the message shown: a key of strings.js and its values

// Messages are kept as keys, so that they change with the language.
function say(key, ...values) {
  saying = [key || '', ...values];
  message.textContent = key ? t(key, ...values) : '';
}

function showTargetName() {
  targetName.textContent = target ? target.names?.[language] || target.name : '';
}

languageListeners.push(() => { say(...saying); showTargetName(); });

// size: diameter in real screen pixels.
function showMap(size) {
  root.style.setProperty('--circle', size / devicePixelRatio + 'px');
  root.classList.add('show-map');
  refresh();
}

function showMenu() {
  root.classList.remove('show-map');
}

function showProgress(percent) {
  if (root.classList.contains('show-map')) say('downloading', percent);
  else sayInPicker('downloading', percent);
}

async function refresh() {
  if (busy) return;
  busy = following = true;
  showingAll = false;
  spots = null; // something else may have been picked
  say('finding');
  try {
    if (!origin) {
      const ready = await pywebview.api.prepare_map();
      if (ready.error) return void say(ready.error);
      origin = ready.origin;
      say('finding');
    }
    if (player) { // something else may have been chosen
      show(await pywebview.api.view());
      say('finding');
    }
    show(await pywebview.api.locate(false));
  } catch (error) {
    say('wentWrong');
    console.error(error);
  } finally {
    busy = false;
  }
}

// Follows the player. If it loses them, the last position stays, faded.
async function refreshQuietly() {
  if (busy || checking || !origin || !root.classList.contains('show-map')) return;
  checking = true;
  try {
    const result = await pywebview.api.locate(true);
    if (busy || result.unchanged) return;
    if (!result.error) show(result);
    else if (player) {
      lost = true;
      // Not at once, as opening a menu for a moment is no reason to say anything.
      if (++misses >= 3) say(result.error);
      draw();
    }
  } finally {
    checking = false;
  }
}

// ---- How often, chosen on the glass ----
const choices = [...document.querySelectorAll('#refresh-setting button')];
let refreshEvery = 0, timer = null; // seconds

function showRefresh(seconds) {
  if (seconds === refreshEvery) return;
  refreshEvery = seconds;
  clearInterval(timer);
  timer = setInterval(refreshQuietly, seconds * 1000);
  for (const choice of choices) {
    choice.setAttribute('aria-pressed', Number(choice.dataset.seconds) === seconds);
  }
}

languageListeners.push(() => {
  for (const choice of choices) choice.textContent = t('seconds', choice.dataset.seconds);
});

for (const choice of choices) {
  choice.onclick = () => pywebview.api.set_refresh(Number(choice.dataset.seconds));
}

function show(result) {
  say(result.error);
  lost = !!result.error;
  misses = 0;
  if (!result.error) {
    ({ player, layer, target } = result);
    if (!target) say('nothingLeft');
    if (following) center();
  }
  showTargetName();
  undo.hidden = !lastFound;
  draw();
}

// The player in the middle, zoomed so the target fits too.
function center() {
  const room = map.clientWidth / 2 - EDGE_ROOM;
  const distance = target ? Math.hypot(target.x - player.x, target.y - player.y) : 0;
  view = { x: player.x, y: player.y, zoom: clampZoom(Math.min(START_ZOOM, room / (distance || 1))) };
}

async function markFound(number, isFound) {
  if (busy || !player || !number) return;
  lastFound = isFound ? number : null;
  following = true;
  showingAll = false;
  spots = null;
  show(await pywebview.api.mark_found(number, isFound));
}

// Zooming shows every spot of the specialty or ore, not just the closest.
async function showAll() {
  showingAll = true;
  if (spots || !player) return;
  const asked = spots = [];
  const result = await pywebview.api.places();
  if (spots !== asked) return; // something else was picked meanwhile
  spots = result;
  draw();
}

// ---- Drawing ----
const clampZoom = zoom => Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, zoom));

function image(name) {
  if (!(name in images)) {
    images[name] = null;
    pywebview.api.map_file(name).then(data => {
      if (!data) return;
      const picture = new Image();
      picture.onload = () => { images[name] = picture; draw(); };
      picture.src = `data:image/${name.endsWith('png') ? 'png' : 'webp'};base64,${data}`;
    });
  }
  return images[name];
}

let drawing = false;
function draw() {
  if (drawing) return;
  drawing = true;
  requestAnimationFrame(() => { drawing = false; paint(); });
}

function paint() {
  const width = map.clientWidth, height = map.clientHeight;
  canvas.width = width * devicePixelRatio;
  canvas.height = height * devicePixelRatio;
  if (!origin || !player) return;
  const pen = canvas.getContext('2d');
  pen.scale(devicePixelRatio, devicePixelRatio);
  const toScreen = (x, y) => [width / 2 + (x - view.x) * view.zoom, height / 2 + (y - view.y) * view.zoom];

  const level = view.zoom * devicePixelRatio > 0.3 ? 1 : 2;
  const size = TILE * UNITS_PER_PIXEL[level]; // units
  const left = view.x + origin[0] - width / 2 / view.zoom, top = view.y + origin[1] - height / 2 / view.zoom;
  for (let i = Math.floor(left / size); i * size < left + width / view.zoom; i++) {
    for (let j = Math.floor(top / size); j * size < top + height / view.zoom; j++) {
      const tile = image(`${level}_${i}_${j}.webp`);
      if (!tile) continue;
      const [x, y] = toScreen(i * size - origin[0], j * size - origin[1]);
      const side = size * view.zoom;
      // Whole pixels, or thin lines show between tiles.
      pen.drawImage(tile, Math.floor(x), Math.floor(y), Math.ceil(side) + 1, Math.ceil(side) + 1);
    }
  }
  if (layer) { // like the game: the layer, on a darkened surface
    pen.fillStyle = '#000000bf';
    pen.fillRect(0, 0, width, height);
    const picture = image(`layer_${layer.id}.png`);
    const [x0, y0] = toScreen(layer.rect[0], layer.rect[1]), [x1, y1] = toScreen(layer.rect[2], layer.rect[3]);
    if (picture) pen.drawImage(picture, x0, y0, x1 - x0, y1 - y0);
  }
  if (showingAll && spots) paintSpots(pen, toScreen, width, height);
  if (target) paintTarget(pen, ...toScreen(target.x, target.y));
  paintPlayer(pen, ...toScreen(player.x, player.y));
}

// Smaller than the closest one's pin, and only dots from far away, where they crowd.
function paintSpots(pen, toScreen, width, height) {
  const size = Math.min(9, Math.max(3, view.zoom * 16));
  pen.lineWidth = 1;
  for (const [id, label, px, py, on] of spots) {
    const [x, y] = toScreen(px, py);
    if (id === target?.id || x < -size || y < -size || x > width + size || y > height + size) continue;
    const icon = size >= 7 && image(`icon_${label}.png`);
    pen.globalAlpha = on === (layer?.id || 0) ? 1 : 0.6; // fainter on another layer
    pen.beginPath();
    pen.arc(x, y, size, 0, 2 * Math.PI);
    pen.fillStyle = icon ? '#2b3140e6' : '#e3c27a';
    pen.fill();
    pen.strokeStyle = icon ? '#ece5d8' : '#222';
    pen.stroke();
    if (icon) pen.drawImage(icon, x - size + 1, y - size + 1, 2 * size - 2, 2 * size - 2);
  }
  pen.globalAlpha = 1;
}

function paintTarget(pen, x, y) {
  pen.beginPath();
  pen.arc(x, y, PIN, 0, 2 * Math.PI);
  pen.fillStyle = '#2b3140e6';
  pen.fill();
  pen.lineWidth = 1.5;
  pen.strokeStyle = '#ece5d8';
  pen.stroke();
  const icon = image(`icon_${target.label}.png`);
  if (icon) pen.drawImage(icon, x - PIN + 2, y - PIN + 2, 2 * PIN - 4, 2 * PIN - 4);
  if (target.layer?.id !== layer?.id) paintOtherLayer(pen, x + PIN - 2, y + PIN - 2);
}

// A small stack of sheets: this target is on another layer than the player.
function paintOtherLayer(pen, x, y) {
  pen.beginPath();
  pen.arc(x, y, 6.5, 0, 2 * Math.PI);
  pen.fillStyle = '#e3c27a';
  pen.fill();
  pen.lineWidth = 1.2;
  pen.strokeStyle = '#222';
  for (const dy of [-1.5, 1.5]) {
    pen.beginPath();
    pen.moveTo(x - 4, y + dy);
    pen.lineTo(x, y + dy - 2.2);
    pen.lineTo(x + 4, y + dy);
    pen.lineTo(x, y + dy + 2.2);
    pen.closePath();
    pen.stroke();
  }
}

// The same arrow as on the game's minimap.
function paintPlayer(pen, x, y) {
  const shape = (color, ...points) => {
    pen.beginPath();
    points.forEach(([px, py]) => pen.lineTo(px, py));
    pen.closePath();
    pen.fillStyle = color;
    pen.fill();
  };
  pen.save();
  pen.globalAlpha = lost ? 0.5 : 1;
  pen.translate(x, y);
  pen.rotate(player.heading * Math.PI / 180);
  pen.shadowColor = '#0088cc';
  pen.shadowBlur = 3;
  shape('#00e8ff', [0, -12], [11, 9], [4, 7.5], [0, 3], [-4, 7.5], [-11, 9]);
  pen.shadowBlur = 0;
  shape('#00ccff', [0, -4], [5.5, 6], [0, 2], [-5.5, 6]);
  shape('#7dffff', [0, 2], [4.5, 7], [0, 11.5], [-4.5, 7]);
  shape('#00ffff', [0, 2], [3.5, 6.5], [0, 10], [-3.5, 6.5]);
  pen.restore();
}

// ---- Mouse ----
function zoomBy(factor, x = map.clientWidth / 2, y = map.clientHeight / 2) {
  following = false;
  showAll();
  const zoom = clampZoom(view.zoom * factor);
  // Keep the spot under the mouse where it is.
  const shift = 1 / view.zoom - 1 / zoom;
  view = { x: view.x + (x - map.clientWidth / 2) * shift, y: view.y + (y - map.clientHeight / 2) * shift, zoom };
  draw();
}

let grabbed = null; // where the mouse was during a drag
canvas.addEventListener('pointerdown', e => {
  if (e.button !== 0) return;
  canvas.setPointerCapture(e.pointerId);
  grabbed = e;
});
canvas.addEventListener('pointermove', e => {
  if (!grabbed) return;
  following = false;
  view.x -= (e.clientX - grabbed.clientX) / view.zoom;
  view.y -= (e.clientY - grabbed.clientY) / view.zoom;
  grabbed = e;
  draw();
});
map.addEventListener('wheel', e => zoomBy(e.deltaY < 0 ? 1.3 : 1 / 1.3, e.clientX, e.clientY));

// Zoom buttons, because the game also reacts to the scroll wheel. Hold to keep zooming.
let zooming = null;
function startZoom(e, factor) {
  if (e.button !== 0) return;
  e.target.setPointerCapture(e.pointerId);
  clearInterval(zooming);
  zoomBy(factor);
  zooming = setInterval(() => zoomBy(factor), 200);
}
document.getElementById('zoom-in').onpointerdown = e => startZoom(e, 1.3);
document.getElementById('zoom-out').onpointerdown = e => startZoom(e, 1 / 1.3);

for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
  addEventListener(type, () => { grabbed = null; clearInterval(zooming); });
}

for (const button of document.querySelectorAll('#kinds button')) {
  const kind = button.dataset.kind;
  button.onclick = () => 'pick' in button.dataset ? openPicker(kind) : pywebview.api.show_on_map(kind);
}
document.getElementById('back').onclick = () => pywebview.api.close_map();
document.getElementById('refresh').onclick = refresh;
document.getElementById('found').onclick = () => markFound(target?.id, true);
undo.onclick = () => markFound(lastFound, false);
undo.hidden = true;
