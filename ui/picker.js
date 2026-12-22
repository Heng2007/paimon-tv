// Picking one specialty or ore: a page of the glass with a button for each, by region.
// Everything is a click, since the overlay can't take typing.
const pickerTitle = document.getElementById('picker-title');
const pickerMessage = document.getElementById('picker-message');
const regionTabs = document.getElementById('regions');
const picks = document.getElementById('picks');
const pickAny = document.getElementById('pick-any');
const icons = {};            // label id -> promise of an image address
let picking = null;          // the kind on the page
let offered = null;          // what the app sent for it
let region = null;           // the tab that is open
let pickerSaying = [''];     // like saying in map.js

function sayInPicker(key, ...values) {
  pickerSaying = [key || '', ...values];
  pickerMessage.textContent = key ? t(key, ...values) : '';
}

async function openPicker(kind) {
  picking = kind;
  offered = null;
  root.classList.add('show-picker');
  sayInPicker('loading');
  showPicks();
  let result;
  try {
    result = await pywebview.api.choices(kind);
  } catch (error) {
    console.error(error);
    result = { error: 'wentWrong' };
  }
  if (picking !== kind) return; // the other one was opened meanwhile
  sayInPicker(result.error);
  if (result.error) return;
  offered = result;
  // The tab with what is picked now, or else the one that was open last.
  const current = result.labels.find(label => label.id === result.only);
  if (result.regions.length) { // ores have none, and leave the tab of the specialties alone
    if (current) region = current.region;
    if (!result.regions.some(({ id }) => id === region)) region = result.regions[0].id;
  }
  showPicks();
}

function closePicker() {
  picking = null;
  root.classList.remove('show-picker');
}

function pick(label) {
  if (!offered) return;
  offered.only = label;
  pywebview.api.show_on_map(picking, label);
  showPicks();
}

function showPicks() {
  if (!picking) return;
  pickerTitle.textContent = t(picking);
  pickAny.hidden = !offered;
  regionTabs.replaceChildren();
  picks.replaceChildren();
  if (!offered) return;
  pickAny.setAttribute('aria-pressed', offered.only == null);
  for (const { id, names } of offered.regions) {
    const tab = document.createElement('button');
    tab.textContent = names[language];
    tab.setAttribute('aria-pressed', id === region);
    tab.onclick = () => { region = id; showPicks(); };
    regionTabs.append(tab);
  }
  for (const label of offered.labels) {
    if (offered.regions.length && label.region !== region) continue;
    const button = document.createElement('button');
    const icon = new Image();
    icon.alt = '';
    iconAddress(label.id).then(address => { icon.src = address; });
    button.append(icon, label.names[language]);
    button.dataset.label = label.id;
    button.setAttribute('aria-pressed', label.id === offered.only);
    button.onclick = () => pick(label.id);
    picks.append(button);
  }
}

function iconAddress(label) {
  return icons[label] ??= pywebview.api.map_file(`icon_${label}.png`)
    .then(data => data ? `data:image/png;base64,${data}` : '');
}

languageListeners.push(() => { sayInPicker(...pickerSaying); showPicks(); });
document.getElementById('close-picker').onclick = closePicker;
document.getElementById('open-settings').addEventListener('click', () => { picking = null; });
pickAny.onclick = () => pick(null);
