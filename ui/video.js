// The video page of the glass. The overlay can't take typing, so the link comes
// from the clipboard. The video plays in its own window, see paimon/video.py.
const pasteVideo = document.getElementById('paste-video');
const lastVideo = document.getElementById('last-video');
const closeVideo = document.getElementById('close-video');
const videoMessage = document.getElementById('video-message');
let videoSaying = ''; // kept, to say it again in another language

function showVideo(summary) {
  closeVideo.hidden = !summary.open;
  lastVideo.hidden = summary.open || !summary.last;
  lastVideo.title = summary.last || '';
  sayVideo(summary.message);
}

// key: which text in strings.js, or nothing.
function sayVideo(key) {
  videoSaying = key || '';
  videoMessage.textContent = videoSaying && t(videoSaying);
}

function openVideo(how) {
  sayVideo('opening');
  how();
}

document.getElementById('open-video').onclick = () => root.classList.add('show-video');
document.getElementById('close-video-page').onclick = () => root.classList.remove('show-video');
pasteVideo.onclick = () => openVideo(() => pywebview.api.paste_video());
lastVideo.onclick = () => openVideo(() => pywebview.api.play_last_video());
closeVideo.onclick = () => pywebview.api.close_video();
languageListeners.push(() => sayVideo(videoSaying));
