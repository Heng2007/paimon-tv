// Stands in for the title bar: drag anywhere to move, drag an edge to resize.
// Buttons, links, inputs and anything inside .no-drag keep their normal clicks.
const EDGE = 8;
const NO_DRAG = 'button, a, input, select, textarea, .no-drag';
const root = document.documentElement;
let dragging = false;

const isMaximized = () => root.classList.contains('maximized');

function edgesAt(e) {
  const edges = [];
  if (e.clientY < EDGE) edges.push('top');
  else if (e.clientY >= innerHeight - EDGE) edges.push('bottom');
  if (e.clientX < EDGE) edges.push('left');
  else if (e.clientX >= innerWidth - EDGE) edges.push('right');
  return edges.join(' ');
}

const CURSORS = {
  'top': 'ns-resize', 'bottom': 'ns-resize', 'left': 'ew-resize', 'right': 'ew-resize',
  'top left': 'nwse-resize', 'bottom right': 'nwse-resize',
  'top right': 'nesw-resize', 'bottom left': 'nesw-resize',
};

addEventListener('pointermove', e => {
  if (!dragging) root.style.cursor = !isMaximized() && CURSORS[edgesAt(e)] || '';
});

addEventListener('pointerdown', async e => {
  if (e.button !== 0 || dragging || isMaximized() || e.target.closest(NO_DRAG)) return;
  dragging = true;
  root.setPointerCapture(e.pointerId); // keep getting events outside the window
  await pywebview.api.start_drag(edgesAt(e));
  while (dragging) await pywebview.api.drag();
});

for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
  addEventListener(type, () => { dragging = false; });
}

document.getElementById('minimize').onclick = () => pywebview.api.minimize();
document.getElementById('maximize').onclick = () => pywebview.api.toggle_maximized();
document.getElementById('close').onclick = () => pywebview.api.close();
