// Accounts, in Settings: each game account has its own "got it" list.
// The names are numbers, since the overlay can't take typing.
const accountLine = document.getElementById('account-line'); // on the first page, like the game's UID
const accountName = document.getElementById('account-name');
const accountFound = document.getElementById('account-found');
const removeAccount = document.getElementById('remove-account');
const addAccount = document.getElementById('add-account');
const CAREFUL = 600; // ms: a second click sooner than this is a double click, not a yes
let account = null, asking = null, askedAt = 0; // asking: timer while "Remove?" shows

function showAccount(summary) {
  if (account && account.number !== summary.number) lastFound = null; // undo was for the other list
  account = summary;
  showAccountName();
  removeAccount.hidden = summary.count < 2;
  addAccount.disabled = summary.full; // not hidden, or Remove would move under the mouse
  stopAsking();
}

function showAccountName() {
  if (!account) return;
  accountLine.textContent = t('accountLine', account.label, account.found);
  accountName.textContent = t('accountName', account.label);
  accountFound.textContent = account.found;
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
  pywebview.api.remove_account(account.number);
};
