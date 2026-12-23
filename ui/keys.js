// The hotkeys that can be changed, in Settings. Click one, then its new key on a drawn
// keyboard, as the overlay never has the real one.
const keyRows = document.querySelectorAll('#settings [data-action]');
const keyChoices = document.getElementById('key-choices');
const keyMessage = document.getElementById('key-message');
let hotkeys = {};       // action -> key
let changing = 'found'; // the action chosen
let takenKey = '';      // the key just clicked, if another app has it

// Called by the app. choices: all keys to choose from.
function showKeys(keys, choices) {
  hotkeys = keys;
  if (!keyChoices.children.length) {
    for (const key of choices) {
      const button = document.createElement('button');
      button.className = 'key';
      button.textContent = key;
      button.onclick = () => pickKey(key);
      keyChoices.append(button);
    }
  }
  markKeys();
}

function markKeys() {
  for (const row of keyRows) {
    row.querySelector('kbd:last-child').textContent = hotkeys[row.dataset.action];
    row.setAttribute('aria-pressed', row.dataset.action === changing);
  }
  for (const button of keyChoices.children) {
    const isOurs = Object.values(hotkeys).includes(button.textContent);
    const isChosen = button.textContent === hotkeys[changing];
    button.setAttribute('aria-pressed', isChosen);
    button.disabled = isOurs && !isChosen; // the other one has it
  }
  keyMessage.textContent = takenKey ? t('keyTaken', takenKey) : t('keyHelp');
}

async function pickKey(key) {
  takenKey = await pywebview.api.set_key(changing, key) ? '' : key;
  markKeys();
}

for (const row of keyRows) {
  row.onclick = () => {
    changing = row.dataset.action;
    takenKey = '';
    markKeys();
  };
}
languageListeners.push(markKeys);
