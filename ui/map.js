// The round map. It is the official embed of genshin-impact-map.appsample.com:
// https://genshin-impact-map.appsample.com/help/embed/
const OCULI = ['Anemoculus', 'Geoculus', 'Electroculus', 'Dendroculus',
  'Hydroculus', 'Pyroculus', 'Cryoculus', 'Lunoculus'];

// size: diameter in real screen pixels.
function showMap(size) {
  const map = document.getElementById('map');
  root.style.setProperty('--circle', size / devicePixelRatio + 'px');
  if (!map.querySelector('iframe')) {
    const frame = document.createElement('iframe');
    frame.src = 'https://genshin-impact-map.appsample.com/location?no_heading=1&names=' + OCULI.join(',');
    map.prepend(frame);
  }
  root.classList.add('show-map');
}

function showMenu() {
  root.classList.remove('show-map');
}

document.getElementById('oculus').onclick = () => pywebview.api.open_map();
document.getElementById('back').onclick = () => pywebview.api.close_map();
