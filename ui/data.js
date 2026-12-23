// The Data page: how many oculi, chests and so on the account in use has. It counts
// what was marked with "got it" on the round map, as the app can't see into the game.
const dataTabs = document.querySelectorAll('#data-tabs button');
const dataTitle = document.getElementById('data-title');
const dataRows = document.getElementById('data-rows');
const dataMessage = document.getElementById('data-message');
// The tab already says these: "Inazuma Shrine of Depths" is just Inazuma there.
const SAID_BY_TAB = { shrines: /( Shrines? of Depths|地灵龛)$/ };
let dataTab = 'all';
let counts = null;      // what the app sent: for each kind its labels, with found and total
let countsAsked = 0;    // so that only the last answer counts
let dataSaying = [''];  // like saying in map.js

function sayInData(key, ...values) {
  dataSaying = [key || '', ...values];
  dataMessage.textContent = key ? t(key, ...values) : '';
}

function openData() {
  counts = null; // they may be another account's
  dataTab = 'all';
  openPage('data');
  sayInData('loading');
  showData();
  loadCounts();
}

async function loadCounts() {
  const asked = ++countsAsked;
  let result;
  try {
    result = await pywebview.api.counts();
  } catch (error) {
    console.error(error);
    result = { error: 'wentWrong' };
  }
  if (asked !== countsAsked) return;
  counts = result.error ? null : result.kinds;
  sayInData(result.error);
  showData();
}

function showData() {
  dataTitle.textContent = account ? nameOf(account) : '';
  for (const tab of dataTabs) tab.setAttribute('aria-pressed', tab.dataset.kind === dataTab);
  dataRows.replaceChildren();
  if (!counts) return;
  sayInData(dataTab === 'all' && 'dataSource'); // the longest list needs the room
  const sum = (labels, what) => labels.reduce((total, label) => total + label[what], 0);
  if (dataTab === 'all') {
    for (const { kind, labels } of counts) addCount(t(kind), sum(labels, 'found'), sum(labels, 'total'));
    return;
  }
  for (const { id, names, found, total } of counts.find(({ kind }) => kind === dataTab).labels) {
    addCount(names[language].replace(SAID_BY_TAB[dataTab], ''), found, total, id);
  }
}

function addCount(words, found, total, label) {
  const row = document.createElement('div'), name = document.createElement('span');
  const value = document.createElement('output');
  row.className = 'row';
  name.textContent = words;
  value.textContent = `${found} / ${total}`;
  if (label) {
    const icon = new Image();
    icon.alt = '';
    iconAddress(label).then(address => { icon.src = address; });
    row.append(icon);
  }
  row.append(name, value);
  dataRows.append(row);
}

languageListeners.push(() => { sayInData(...dataSaying); showData(); });
document.getElementById('open-data').onclick = openData;
for (const tab of dataTabs) {
  tab.onclick = () => { dataTab = tab.dataset.kind; showData(); showTitle(); };
}
