// Every piece of text the page shows, in English and Simplified Chinese.
// Python's own message boxes are in paimon/strings.py. Game terms follow the
// official Chinese names (the ones HoYoverse's map uses with lang=zh-cn).
//
// In the page: data-text="key" sets an element's text, data-title="key" its tooltip.
// In code: t('key', ...values). A function entry takes those values.
const STRINGS = {
  en: {
    oculi: 'Oculus', chests: 'Chests', waypoints: 'Waypoints', shrines: 'Shrines',
    puzzles: 'Puzzles', ores: 'Ores', specialties: 'Specialties',
    any: 'Any',
    anyHint: 'Show the nearest of any kind',
    loading: 'Loading…',
    account: 'Account',
    previousAccount: 'Previous account',
    nextAccount: 'Next account',
    addAccount: 'Add an account',
    removeAccount: 'Remove this account and its list',
    removeAsk: 'Remove?',
    accountLine: (number, found) => `Account ${number} · ${found} found`,
    settings: 'Settings',
    back: 'Back',
    language: 'Language',
    mapRefresh: 'Map refresh',
    seconds: seconds => `${seconds} s`,
    minimize: 'Minimize',
    maximize: 'Maximize / restore',
    close: 'Close',
    refresh: 'Find me again',
    found: 'Got it, show the next one',
    undo: "Undo: I don't have it yet",
    zoomOut: 'Zoom out',
    zoomIn: 'Zoom in',
    finding: 'Finding you…',
    downloading: percent => `Downloading the map: ${percent}%`,
    wentWrong: 'Something went wrong. Press refresh to try again.',
    nothingLeft: 'Nothing left to find here!',
    // Errors that Python sends by name, see paimon/guide.py.
    unknown: "Can't tell where you are. Open the game's map (M) for a moment.",
    downloadFailed: 'Could not download the map. Check your internet, then press refresh.',
  },
  zh: {
    oculi: '神瞳', chests: '宝箱', waypoints: '传送点', shrines: '地灵龛',
    puzzles: '解谜', ores: '矿物', specialties: '区域特产',
    any: '任意',
    anyHint: '显示最近的任意一种',
    loading: '正在加载…',
    account: '账号',
    previousAccount: '上一个账号',
    nextAccount: '下一个账号',
    addAccount: '添加账号',
    removeAccount: '删除这个账号和它的记录',
    removeAsk: '删除？',
    accountLine: (number, found) => `账号 ${number} · 已找到 ${found}`,
    settings: '设置',
    back: '返回',
    language: '语言',
    mapRefresh: '地图刷新',
    seconds: seconds => `${seconds} 秒`,
    minimize: '最小化',
    maximize: '最大化 / 还原',
    close: '关闭',
    refresh: '重新定位',
    found: '已获得，显示下一个',
    undo: '撤销：还没拿到',
    zoomOut: '缩小',
    zoomIn: '放大',
    finding: '正在定位…',
    downloading: percent => `正在下载地图：${percent}%`,
    wentWrong: '出错了，请按刷新重试。',
    nothingLeft: '这里已经全部找完了！',
    unknown: '无法确定你的位置。请打开游戏地图（M）片刻。',
    downloadFailed: '无法下载地图。请检查网络，然后按刷新。',
  },
};

let language = 'en';
const languageListeners = []; // functions that show their text again after a switch

// Text for a key; a key that is not here is shown as it is.
function t(key, ...values) {
  const text = STRINGS[language][key] ?? STRINGS.en[key] ?? key;
  return typeof text === 'function' ? text(...values) : text;
}

function applyLanguage() {
  document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en';
  for (const element of document.querySelectorAll('[data-text]')) element.textContent = t(element.dataset.text);
  for (const element of document.querySelectorAll('[data-title]')) element.title = t(element.dataset.title);
  for (const choice of document.querySelectorAll('#language-setting button')) {
    choice.setAttribute('aria-pressed', choice.dataset.language === language);
  }
  languageListeners.forEach(listener => listener());
}

// Called by the app with the saved language.
function showLanguage(chosen) {
  if (!(chosen in STRINGS) || chosen === language && document.documentElement.dataset.translated) return;
  language = chosen;
  document.documentElement.dataset.translated = 'yes';
  applyLanguage();
}

for (const choice of document.querySelectorAll('#language-setting button')) {
  choice.onclick = () => pywebview.api.set_language(choice.dataset.language);
}
