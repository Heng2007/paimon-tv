// The hotkey for "got it" on the round map, in Settings. It is picked by a click on a
// drawn keyboard, as the overlay never has the real one.
const foundKey = document.getElementById('found-key');
const foundKeys = document.getElementById('found-keys');
const keyMessage = document.getElementById('key-message');
let takenKey = ''; // the one just clicked, if another app has it

function sayAboutKeys() {
  keyMessage.textContent = takenKey ? t('keyTaken', takenKey) : t('keyHelp');
}

// Called by the app. keys: those to choose from.
function showFoundKey(key, keys) {
  foundKey.textContent = key;
  if (!foundKeys.children.length) {
    for (const each of keys) {
      const button = document.createElement('button');
      button.className = 'key';
      button.textContent = each;
      button.onclick = () => pickKey(each);
      foundKeys.append(button);
    }
  }
  for (const button of foundKeys.children) button.setAttribute('aria-pressed', button.textContent === key);
}

async function pickKey(key) {
  takenKey = await pywebview.api.set_found_key(key) ? '' : key;
  sayAboutKeys();
}

languageListeners.push(sayAboutKeys);
