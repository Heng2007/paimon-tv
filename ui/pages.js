// The pages of the glass: the first page (no class), and one for each name in PAGES,
// shown by the class "show-<name>" on the root. In Settings, one section shows at a time.
const PAGES = ['settings', 'video', 'picker', 'data', 'rename'];
const pageTitle = document.getElementById('page-title');
const pageIcon = document.querySelector('#page-icon use');
const sections = document.querySelectorAll('#settings section');
const sectionTabs = document.querySelectorAll('#setting-tabs button');
let page = '';           // '' is the first page
let section = 'account'; // the one last opened in Settings

function openPage(name) {
  page = name;
  if (name !== 'picker') picking = null; // a list still on its way is not wanted any more
  for (const each of PAGES) root.classList.toggle('show-' + each, each === name);
  document.getElementById('open-home').setAttribute('aria-pressed', name === '');
  document.getElementById('open-video').setAttribute('aria-pressed', name === 'video');
  document.getElementById('menu').scrollTop = 0; // on a narrow glass the pages share it
  showTitle();
}

function openSection(name) {
  section = name;
  for (const each of sections) each.hidden = each.dataset.section !== name;
  for (const tab of sectionTabs) tab.setAttribute('aria-pressed', tab.dataset.section === name);
  showTitle();
}

// Where you are, like "Settings / Audio" in the game.
function showTitle() {
  const path = {
    '': ['Paimon TV', 'map'], video: ['Paimon TV', 'video'],
    settings: ['settings', section], picker: ['map', picking],
    data: ['data', dataTab], rename: ['settings', 'account'],
  }[page];
  pageTitle.textContent = path.map(key => t(key)).join(' / ');
  pageIcon.setAttribute('href', ['settings', 'rename'].includes(page) ? '#gears' : '#compass');
}

languageListeners.push(showTitle);
document.getElementById('open-home').onclick = () => openPage('');
document.getElementById('open-video').onclick = () => openPage('video');
document.getElementById('leave-page').onclick = () => openPage(page === 'rename' ? 'settings' : '');
document.getElementById('open-settings').onclick = () => openPage(page === 'settings' ? '' : 'settings');
for (const tab of sectionTabs) {
  tab.onclick = () => {
    if (page !== 'settings') openPage('settings'); // from giving a name
    openSection(tab.dataset.section);
  };
}
openPage('');
openSection(section);
