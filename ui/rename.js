// Giving the account a name of one's own, in Settings. The overlay never has the
// keyboard, so the keys are drawn here to be clicked. What they lack, such as
// Chinese, comes from the clipboard.
const KEY_ROWS = ['1234567890', 'qwertyuiop', 'asdfghjkl\'', 'zxcvbnm-_.'];
const typedName = document.getElementById('typed-name');
const letterKeys = document.getElementById('letter-keys');
const shiftKey = document.getElementById('shift-key');
let typed = '', capital = true;

function openRename() {
  if (!account) return;
  typed = account.name || '';
  capital = !typed;
  openPage('rename');
  showTyped();
}

function type(text) {
  // Cut by whole characters, as some take two places in a string.
  typed = [...typed + text].slice(0, account.longest).join('').trimStart();
  capital = false;
  showTyped();
}

function showTyped() {
  // Without a name of its own, the account keeps its number, shown faintly.
  typedName.textContent = typed || (account ? nameOf({ number: account.number }) : '');
  typedName.classList.toggle('empty', !typed);
  shiftKey.setAttribute('aria-pressed', capital);
  for (const key of letterKeys.children) {
    key.textContent = capital ? key.dataset.letter.toUpperCase() : key.dataset.letter;
  }
}

for (const letter of KEY_ROWS.join('')) {
  const key = document.createElement('button');
  key.className = 'key';
  key.dataset.letter = letter;
  key.onclick = () => type(key.textContent);
  letterKeys.append(key);
}

languageListeners.push(showTyped);
shiftKey.onclick = () => { capital = !capital; showTyped(); };
document.getElementById('space-key').onclick = () => type(' ');
document.getElementById('erase-key').onclick = () => {
  typed = [...typed].slice(0, -1).join('');
  showTyped();
};
document.getElementById('paste-key').onclick = async () => type(await pywebview.api.clipboard_name());
document.getElementById('rename-account').onclick = openRename;
document.getElementById('save-name').onclick = () => {
  pywebview.api.rename_account(account.index, typed);
  openPage('settings');
};
