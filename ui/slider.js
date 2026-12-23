// A line with a diamond to drag, like Volume in the game. It only stops at the values
// it is given, evenly spaced. A click on the line works too.
let sliding = null; // the slider being dragged

// row: has an <output> for the value and a .slider for the line.
// words: value -> text. save: called once a drag or click ends on another value.
// preview: called for each value passed on the way.
function makeSlider(row, { words, save, preview = () => {} }) {
  const line = row.querySelector('.slider'), box = row.querySelector('output');
  let stops = [], value = null; // value: what the app has
  let at = 0;                   // which stop shows

  function show(stop) {
    at = stop;
    line.style.setProperty('--at', at / (stops.length - 1));
    box.textContent = words(stops[at]);
  }

  function move(e) {
    const { left, width } = line.getBoundingClientRect();
    if (!width) return; // the page is not showing
    const stop = Math.round((e.clientX - left) / width * (stops.length - 1));
    const wanted = Math.min(stops.length - 1, Math.max(0, stop));
    if (wanted === at) return;
    show(wanted);
    preview(stops[at]);
  }

  const slider = {
    // From the app. During a drag the mouse decides, and saves in the end.
    set(newValue, newStops) {
      stops = newStops;
      value = newValue;
      if (sliding !== slider) slider.reset();
    },
    reset() {
      if (value === null) return;
      const nearest = stops.reduce((a, b) => Math.abs(b - value) < Math.abs(a - value) ? b : a);
      show(stops.indexOf(nearest));
    },
    end() {
      row.classList.remove('sliding');
      if (stops[at] !== value) save(value = stops[at]);
    },
  };

  line.addEventListener('pointerdown', e => {
    if (e.button !== 0 || !stops.length) return;
    endSlide();
    sliding = slider;
    row.classList.add('sliding');
    line.setPointerCapture(e.pointerId);
    move(e);
  });
  // The release too: moves are skipped while the page is behind, see mouse.py.
  for (const type of ['pointermove', 'pointerup']) {
    line.addEventListener(type, e => { if (sliding === slider) move(e); });
  }
  languageListeners.push(() => { if (stops.length) show(at); });
  return slider;
}

// Also called when the map opens, as the line is gone then.
function endSlide() {
  const slider = sliding;
  sliding = null;
  slider?.end();
}

for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) addEventListener(type, endSlide);

// How dark the glass is, also changed with Alt+- and Alt+=.
const setDarkness = percent => root.style.setProperty('--darkness', percent + '%');
const darknessSlider = makeSlider(document.getElementById('darkness-setting'), {
  words: percent => percent + '%',
  preview: setDarkness,
  save: percent => pywebview.api.set_darkness(percent),
});

function showDarkness(percent, choices) {
  if (sliding !== darknessSlider) setDarkness(percent);
  darknessSlider.set(percent, choices);
}
