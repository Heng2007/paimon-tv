// Accounts on the glass: each game account has its own "got it" list.
// The names are numbers, since the overlay can't take typing.
const accountName = document.getElementById('account-name');
const removeAccount = document.getElementById('remove-account');
const addAccount = document.getElementById('add-account');
const CAREFUL = 600; // ms: a second click sooner than this is a double click, not a yes
let account = null, asking = null, askedAt = 0; // asking: timer while "Remove?" shows

function showAccount(summary) {
  if (account && account.number !== summary.number) lastFound = null; // undo was for the other list
  account = summary;
  showAccountName();
  removeAccount.hidden = summary.count < 2;
  addAccount.hidden = summary.full;
  stopAsking();
}

function showAccountName() {
  if (account) accountName.textContent = t('accountLine', account.label, account.found);
}

languageListeners.push(() => {
  showAccountName();
  if (asking) removeAccount.textContent = t('removeAsk');
});

function stopAsking() {
  clearTimeout(asking);
  asking = null;
  removeAccount.classList.remove('asking');
  removeAccount.innerHTML = '&#xE74D;';
}

document.getElementById('previous-account').onclick = () => pywebview.api.switch_account(-1);
document.getElementById('next-account').onclick = () => pywebview.api.switch_account(1);
addAccount.onclick = () => pywebview.api.add_account();

// Removing throws away a list that took a long time to make, so ask first.
removeAccount.onclick = () => {
  if (!asking) {
    removeAccount.classList.add('asking');
    removeAccount.textContent = t('removeAsk');
    asking = setTimeout(stopAsking, 3000);
    askedAt = performance.now();
    return;
  }
  if (performance.now() - askedAt < CAREFUL) return;
  stopAsking();
  pywebview.api.remove_account(account.number);
};
