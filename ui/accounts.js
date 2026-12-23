// Accounts, in Settings: each game account has its own name (see rename.js) and
// "got it" list (see data.js).
const accountLine = document.querySelector('#account-line span'); // on the first page, like the game's UID
const accountName = document.getElementById('account-name');
const removeAccount = document.getElementById('remove-account');
const addAccount = document.getElementById('add-account');
const CAREFUL = 600; // ms: a second click sooner than this is a double click, not a yes
let account = null, asking = null, askedAt = 0; // asking: timer while "Remove?" shows

function showAccount(summary) {
  if (account && account.index !== summary.index) lastFound = null; // undo was for the other list
  const newCounts = account && (account.index !== summary.index || account.found !== summary.found);
  account = summary;
  if (newCounts && page === 'data') loadCounts(); // the map was opened from there
  showAccountName();
  removeAccount.hidden = summary.count < 2;
  addAccount.disabled = summary.full; // not hidden, or Remove would move under the mouse
  stopAsking();
}

// The user's own name for it, or "Account 2" in the language of the page.
function nameOf({ name, number }) {
  return name || t('accountName', number);
}

function showAccountName() {
  if (account) accountLine.textContent = accountName.textContent = nameOf(account);
}

languageListeners.push(showAccountName);

function stopAsking() {
  clearTimeout(asking);
  asking = null;
  removeAccount.classList.remove('asking');
}

document.getElementById('previous-account').onclick = () => pywebview.api.switch_account(-1);
document.getElementById('next-account').onclick = () => pywebview.api.switch_account(1);
addAccount.onclick = () => pywebview.api.add_account();

// Removing throws away a list that took a long time to make, so ask first.
removeAccount.onclick = () => {
  if (!asking) {
    removeAccount.classList.add('asking'); // shows "Remove?"
    asking = setTimeout(stopAsking, 3000);
    askedAt = performance.now();
    return;
  }
  if (performance.now() - askedAt < CAREFUL) return;
  stopAsking();
  pywebview.api.remove_account(account.index);
};
