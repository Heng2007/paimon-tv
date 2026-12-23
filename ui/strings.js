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
    loading: 'Loading…',
    map: 'Map',
    findOnMap: 'Find on the Map',
    pickOne: 'Pick One to Find',
    account: 'Account',
    accountSettings: 'Account Settings',
    accountInUse: 'Account in use',
    previousAccount: 'Previous account',
    nextAccount: 'Next account',
    addAccount: 'Add an account',
    removeAccount: 'Remove this account and its list',
    removeAsk: 'Remove?',
    accountName: number => `Account ${number}`,
    renameAccount: 'Change its name',
    newName: 'Name of This Account',
    pasteName: 'Paste',
    pasteNameHelp: 'Paste a name you copied, such as a Chinese one',
    save: 'Save',
    shift: 'Capital letters',
    space: 'Space',
    erase: 'Delete the last letter',
    data: 'Data',
    all: 'All',
    dataSource: 'Counts your "got it" marks on the round map.',
    settings: 'Settings',
    back: 'Back',
    display: 'Display',
    roundMap: 'Round Map',
    mapRefresh: 'Map refresh',
    travel: 'Show waypoints',
    travelHelp: "Shows all waypoints on the round map, and on the game's map (M) the one closest to the video's character",
    window: 'Window',
    darkness: 'Darkness',
    language: 'Language',
    languageSettings: 'Language Settings',
    seconds: seconds => `${seconds} s`,
    minimize: 'Minimize',
    maximize: 'Maximize / restore',
    close: 'Close',
    refresh: 'Find me again',
    found: 'Got it, show the next one',
    undo: "Undo: I don't have it yet",
    gotIt: thing => `Got it: ${thing.names.en}`,
    undone: thing => `Undone: ${thing.names.en}`,
    zoomOut: 'Zoom out',
    zoomIn: 'Zoom in',
    finding: 'Finding you…',
    downloading: percent => `Downloading the map: ${percent}%`,
    wentWrong: 'Something went wrong. Press refresh to try again.',
    nothingLeft: 'Nothing left to find here!',
    video: 'Video',
    pasteVideo: 'Paste & play',
    pasteVideoHelp: 'Copy a video link first (YouTube, Bilibili, ...)',
    lastVideo: 'Play last',
    closeVideo: 'Close video',
    followVideo: 'On the map',
    followVideoHelp: "Show the video's character on the round map",
    keys: 'Keys',
    foundKey: 'Mark as "got it"',
    undoKey: 'Undo "got it"',
    keyHelp: 'Pick a line, then click its new key. Best is one that the game does not use.',
    keyTaken: key => `Another app already uses Alt+${key}. Click another key.`,
    playPause: 'Play / pause',
    skip: '5 s back / forward',
    volume: 'Volume down / up',
    fill: 'Fill the window',
    opening: 'Opening…',
    // Errors that Python sends by name, see paimon/guide.py and paimon/video.py.
    clipboardEmpty: 'The clipboard has no text. Copy a video link first.',
    notALink: 'The clipboard has text, not a link. Copy a video link first.',
    notWeb: 'Only web links (http or https) can be played.',
    noLastVideo: 'No video yet.',
    videoFailed: 'The video window did not open. Restart Paimon TV and try again.',
    unknown: "Can't tell where you are. Open the game's map (M) for a moment.",
    downloadFailed: 'Could not download the map. Check your internet, then press refresh.',
  },
  zh: {
    oculi: '神瞳', chests: '宝箱', waypoints: '传送点', shrines: '地灵龛',
    puzzles: '解谜', ores: '矿物', specialties: '区域特产',
    loading: '正在加载…',
    map: '地图',
    findOnMap: '在地图上寻找',
    pickOne: '选择要寻找的一种',
    account: '账号',
    accountSettings: '账号设置',
    accountInUse: '当前账号',
    previousAccount: '上一个账号',
    nextAccount: '下一个账号',
    addAccount: '添加账号',
    removeAccount: '删除这个账号和它的记录',
    removeAsk: '删除？',
    accountName: number => `账号 ${number}`,
    renameAccount: '修改名称',
    newName: '这个账号的名称',
    pasteName: '粘贴',
    pasteNameHelp: '粘贴你复制的名称，例如中文名',
    save: '保存',
    shift: '大写字母',
    space: '空格',
    erase: '删除最后一个字',
    data: '数据',
    all: '全部',
    dataSource: '统计的是你在圆形地图上标记为“已获得”的数量。',
    settings: '设置',
    back: '返回',
    display: '显示',
    roundMap: '圆形地图',
    mapRefresh: '地图刷新',
    travel: '显示传送锚点',
    travelHelp: '在圆形地图上显示所有传送锚点，并在游戏的大地图（M）上圈出离视频角色最近的一个',
    window: '窗口',
    darkness: '背景暗度',
    language: '语言',
    languageSettings: '语言设置',
    seconds: seconds => `${seconds} 秒`,
    minimize: '最小化',
    maximize: '最大化 / 还原',
    close: '关闭',
    refresh: '重新定位',
    found: '已获得，显示下一个',
    undo: '撤销：还没拿到',
    gotIt: thing => `已获得：${thing.names.zh}`,
    undone: thing => `已撤销：${thing.names.zh}`,
    zoomOut: '缩小',
    zoomIn: '放大',
    finding: '正在定位…',
    downloading: percent => `正在下载地图：${percent}%`,
    wentWrong: '出错了，请按刷新重试。',
    nothingLeft: '这里已经全部找完了！',
    video: '视频',
    pasteVideo: '粘贴并播放',
    pasteVideoHelp: '请先复制视频链接（哔哩哔哩、YouTube 等）',
    lastVideo: '播放上一个',
    closeVideo: '关闭视频',
    followVideo: '在地图上显示',
    followVideoHelp: '在圆形地图上显示视频里的角色',
    keys: '快捷键',
    foundKey: '标记为“已获得”',
    undoKey: '撤销“已获得”',
    keyHelp: '先选择一项，再点击新的按键。最好选游戏里没有用到的键。',
    keyTaken: key => `Alt+${key} 已被其他程序占用，请点击别的键。`,
    playPause: '播放 / 暂停',
    skip: '后退 / 前进 5 秒',
    volume: '音量减 / 加',
    fill: '画面铺满窗口',
    opening: '正在打开…',
    clipboardEmpty: '剪贴板里没有文字。请先复制视频链接。',
    notALink: '剪贴板里的文字不是链接。请先复制视频链接。',
    notWeb: '只能播放网页链接（http 或 https）。',
    noLastVideo: '还没有播放过视频。',
    videoFailed: '视频窗口无法打开。请重启 Paimon TV 后再试。',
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
