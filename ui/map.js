// The round map: the player and the nearest oculus, chest or other thing chosen on
// the glass, drawn on a canvas.
// Positions are in map units, see paimon/worldmap.py.
const TILE = 256;
const UNITS_PER_PIXEL = { 1: 2, 2: 4 };
const MIN_ZOOM = 0.03, MAX_ZOOM = 3; // screen pixels per map unit
const START_ZOOM = 1.2;              // the closest a refresh zooms in by itself
const PIN = 13;                      // half a pin's width
const EDGE_ROOM = 52;                // keeps the pin clear of the buttons
const GUIDE_ROOM = 22;               // the same for the video's character, which can go nearer the edge
const GUIDE_ZOOM = 0.25;             // and the widest view that is shown to get them in
const WAYPOINT = 28, WAYPOINT_UNITS = 80; // the side of a waypoint's icon: pixels at most, and map units
const SMALLEST_ICON = 10;            // pixels; below that it is a dot
const STATUE = 2;                    // label id; shown larger, like in the game

const map = document.getElementById('map');
const canvas = document.getElementById('map-view');
const message = document.getElementById('map-message');
const undo = document.getElementById('undo');
const [targetName, waypointName] = document.querySelectorAll('#map-name span');
const travel = document.getElementById('travel');
const images = {};      // file name -> Image, or null if there is none
let origin = null;      // set once the map is ready
let view = { x: 0, y: 0, zoom: START_ZOOM }; // what is in the middle
let player = null, layer = null, target = null, // layer: underground or underwater, or null
  busy = false;
let guide = null;       // the video's character, see followVideoCharacter
let waypoints = [];     // all of them: [id, label, x, y, layer]
let waypoint = null;    // the one to teleport to, see findWaypoint
let closed = new Set(); // ids of those that show as locked on the game's map, or not at all
let showingWaypoints = true; // a setting
let following = true;   // keep the player in the middle, until the user moves the map
let lost = false;       // the player shown is where they were last seen
let checking = false;   // an automatic refresh is running
let misses = 0;         // automatic refreshes in a row that did not find the player
let spots = null;       // every spot of what was picked, shown once the user zooms; null = not asked yet
let showingAll = false; // the user zoomed
let saying = [''];      // the message shown: a key of strings.js and its values
const BRIEF = ['gotIt', 'undone']; // what the hotkeys say; these go by themselves

// Messages are kept as keys, so that they change with the language.
function say(key, ...values) {
  saying = [key || '', ...values];
  message.textContent = key ? t(key, ...values) : '';
  message.classList.toggle('low', BRIEF.includes(key)); // no reason to cover the player
}

function showNames() {
  const name = thing => thing ? thing.names?.[language] || thing.name : '';
  targetName.textContent = name(target);
  waypointName.textContent = waypoint?.id === target?.id ? '' : name(waypoint);
}

languageListeners.push(() => { say(...saying); showNames(); });

// size: diameter in real screen pixels.
function showMap(size) {
  endSlide();
  root.style.setProperty('--circle', size / devicePixelRatio + 'px');
  root.classList.add('show-map');
  guide = waypoint = null; // the video may have been closed
  refresh();
}

function showMenu() {
  root.classList.remove('show-map');
}

function showProgress(percent) {
  if (root.classList.contains('show-map')) say('downloading', percent);
  else (page === 'data' ? sayInData : sayInPicker)('downloading', percent);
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
      ({ origin, waypoints } = ready);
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

// The character of the video playing, if there is one. Not while a refresh is running,
// since both search the map.
let askingVideo = false;
async function followVideoCharacter() {
  if (askingVideo || busy || !origin || !root.classList.contains('show-map')) return;
  askingVideo = true;
  try {
    const result = await pywebview.api.follow_video();
    if (result.unchanged || !result.video && !guide) return;
    guide = result.video;
    if (following && player) center();
    draw();
  } finally {
    askingVideo = false;
    findWaypoint();
  }
}

// The waypoint closest to the video's character, or else to the pin, see paimon/travel.py.
let askingWaypoint = false;
async function findWaypoint() {
  if (askingWaypoint) return;
  askingWaypoint = true;
  try {
    const found = await pywebview.api.waypoint();
    if (found.nearest?.id === waypoint?.id && found.closed.length === closed.size
      && found.closed.every(id => closed.has(id))) return;
    waypoint = found.nearest;
    closed = new Set(found.closed);
    showNames();
    draw();
  } finally {
    askingWaypoint = false;
  }
}

function showTravel(on) {
  showingWaypoints = on;
  travel.setAttribute('aria-pressed', on);
  draw();
}
travel.onclick = () => pywebview.api.toggle_travel();

// ---- How often, chosen in Settings ----
const refreshSlider = makeSlider(document.getElementById('refresh-setting'), {
  words: seconds => t('seconds', seconds),
  save: seconds => pywebview.api.set_refresh(seconds),
});
let refreshEvery = 0, timer = null, videoTimer = null; // seconds

function showRefresh(seconds, choices) {
  refreshSlider.set(seconds, choices);
  if (seconds === refreshEvery) return;
  refreshEvery = seconds;
  clearInterval(timer);
  timer = setInterval(refreshQuietly, seconds * 1000);
  clearInterval(videoTimer);
  videoTimer = setInterval(followVideoCharacter, Math.max(1, seconds) * 1000);
}

function show(result) {
  if (result.error || !BRIEF.includes(saying[0])) say(result.error);
  lost = !!result.error;
  misses = 0;
  if (!result.error) {
    ({ player, layer, target } = result);
    undo.hidden = !result.canUndo;
    if (!target) say('nothingLeft');
    if (following) center();
  }
  showNames();
  draw();
  findWaypoint();
}

// The player in the middle, zoomed so the target fits too, and the video's character
// unless that takes a much wider view.
function center() {
  const fit = (thing, room) => room / (Math.hypot(thing.x - player.x, thing.y - player.y) || 1);
  let zoom = Math.min(START_ZOOM, target ? fit(target, map.clientWidth / 2 - EDGE_ROOM) : Infinity);
  if (guide) {
    const both = Math.min(zoom, fit(guide, map.clientWidth / 2 - GUIDE_ROOM));
    if (both > GUIDE_ZOOM) zoom = both;
  }
  view = { x: player.x, y: player.y, zoom: clampZoom(zoom) };
}

async function markFound() {
  if (busy || !player || !target) return;
  const thing = target;
  await showNext(pywebview.api.mark_found(thing.id));
  return thing;
}

// Takes back the last one, then the one before it, and so on. Returns which.
async function undoFound() {
  if (busy || !player || undo.hidden) return;
  return (await showNext(pywebview.api.undo_found())).undone;
}

async function showNext(answer) {
  following = true;
  showingAll = false;
  spots = null;
  const result = await answer;
  show(result);
  return result;
}

// The hotkeys for these two. The mouse is elsewhere then, so they say what they did.
const gotIt = async () => sayBriefly('gotIt', await markFound());
const takeBack = async () => sayBriefly('undone', await undoFound());

function sayBriefly(key, thing) {
  // Not over another message: nothing is left, or it went wrong.
  if (!thing || saying[0] && !BRIEF.includes(saying[0])) return;
  say(key, thing);
  setTimeout(() => { if (saying[1] === thing) say(); }, 2000);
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
const PLAYER_COLORS = { glow: '#0088cc', body: '#00e8ff', middle: '#00ccff', tail: '#7dffff', tip: '#00ffff' };
const GUIDE_COLORS = { glow: '#000', body: '#ffd800', middle: '#ffb000', tail: '#fff3a0', tip: '#ffe94d' };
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
  if (showingWaypoints) paintWaypoints(pen, toScreen, width, height);
  if (showingAll && spots) paintSpots(pen, toScreen, width, height);
  if (waypoint && waypoint.id !== target?.id) paintNearest(pen, ...toScreen(waypoint.x, waypoint.y));
  if (target) paintTarget(pen, ...toScreen(target.x, target.y));
  if (guide) paintGuide(pen, ...toScreen(guide.x, guide.y), width / 2);
  paintArrow(pen, ...toScreen(player.x, player.y), player.heading, lost, PLAYER_COLORS);
}

// The video's character. Outside the circle, chevrons at the edge point to them:
// one if near, up to three if far.
function paintGuide(pen, x, y, middle) {
  const away = Math.hypot(x - middle, y - middle);
  if (away < middle - 12) {
    paintArrow(pen, x, y, guide.heading, guide.lost, GUIDE_COLORS);
    if (guide.layer?.id !== layer?.id) paintOtherLayer(pen, x + 11, y + 11);
    return;
  }
  const distance = Math.hypot(guide.x - player.x, guide.y - player.y);
  const count = distance < 500 ? 1 : distance < 2000 ? 2 : 3;
  pen.save();
  pen.globalAlpha = guide.lost ? 0.5 : 1;
  pen.translate(middle, middle);
  pen.rotate(Math.atan2(y - middle, x - middle));
  pen.lineCap = pen.lineJoin = 'round';
  for (const [color, width] of [['#000', 7], [GUIDE_COLORS.body, 3.5]]) {
    pen.strokeStyle = color;
    pen.lineWidth = width;
    pen.beginPath();
    for (let i = 0; i < count; i++) {
      const tip = middle - 8 - 7 * i;
      pen.moveTo(tip - 6, -8);
      pen.lineTo(tip, 0);
      pen.lineTo(tip - 6, 8);
    }
    pen.stroke();
  }
  pen.restore();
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

// Every waypoint, statue and domain, with the game's own icons: gray if locked. From far
// away, where they crowd, most are only dots.
function paintWaypoints(pen, toScreen, width, height) {
  for (const [id, label, px, py, on] of waypoints) {
    const [x, y] = toScreen(px, py);
    if (id === target?.id || id === waypoint?.id || x < -WAYPOINT || y < -WAYPOINT
      || x > width + WAYPOINT || y > height + WAYPOINT) continue;
    pen.globalAlpha = on === (layer?.id || 0) ? 1 : 0.6; // fainter on another layer
    paintWaypoint(pen, x, y, label, closed.has(id));
  }
  pen.globalAlpha = 1;
}

function paintWaypoint(pen, x, y, label, isClosed) {
  const side = Math.min(WAYPOINT, view.zoom * WAYPOINT_UNITS) * (label === STATUE ? 1.3 : 1);
  const icon = side >= SMALLEST_ICON && image(`icon_${label}.png`);
  if (icon) {
    if (isClosed) pen.filter = 'grayscale(1)';
    pen.drawImage(icon, x - side / 2, y - side / 2, side, side);
    pen.filter = 'none';
    return;
  }
  pen.beginPath();
  pen.arc(x, y, 2, 0, 2 * Math.PI);
  pen.fillStyle = isClosed ? '#999' : '#5cc8ff';
  pen.fill();
  pen.lineWidth = 1;
  pen.strokeStyle = '#0009';
  pen.stroke();
}

// The one to teleport to, in a ring of the same color as on the game's map.
function paintNearest(pen, x, y) {
  const icon = image(`icon_${waypoint.label}.png`);
  if (icon) pen.drawImage(icon, x - WAYPOINT / 2, y - WAYPOINT / 2, WAYPOINT, WAYPOINT);
  pen.beginPath();
  pen.arc(x, y, 15, 0, 2 * Math.PI);
  for (const [color, width] of [['#000a', 4.5], [guide ? GUIDE_COLORS.body : '#ece5d8', 2.5]]) {
    pen.strokeStyle = color;
    pen.lineWidth = width;
    pen.stroke();
  }
  if (waypoint.layer?.id !== layer?.id) paintOtherLayer(pen, x + 12, y + 12);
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
function paintArrow(pen, x, y, heading, faded, colors) {
  const shape = (color, ...points) => {
    pen.beginPath();
    points.forEach(([px, py]) => pen.lineTo(px, py));
    pen.closePath();
    pen.fillStyle = color;
    pen.fill();
  };
  pen.save();
  pen.globalAlpha = faded ? 0.5 : 1;
  pen.translate(x, y);
  pen.rotate(heading * Math.PI / 180);
  pen.shadowColor = colors.glow;
  pen.shadowBlur = 3;
  shape(colors.body, [0, -12], [11, 9], [4, 7.5], [0, 3], [-4, 7.5], [-11, 9]);
  pen.shadowBlur = 0;
  shape(colors.middle, [0, -4], [5.5, 6], [0, 2], [-5.5, 6]);
  shape(colors.tail, [0, 2], [4.5, 7], [0, 11.5], [-4.5, 7]);
  shape(colors.tip, [0, 2], [3.5, 6.5], [0, 10], [-3.5, 6.5]);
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
document.getElementById('found').onclick = markFound;
undo.onclick = undoFound;
undo.hidden = true;
