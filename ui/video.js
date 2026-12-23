// The video page of the glass. The overlay can't take typing, so the link comes
// from the clipboard. The video plays in its own window, see paimon/video.py.
const pasteVideo = document.getElementById('paste-video');
const lastVideo = document.getElementById('last-video');
const closeVideo = document.getElementById('close-video');
const followVideo = document.getElementById('follow-video');
const videoMessage = document.getElementById('video-message');

function showVideo(summary) {
  closeVideo.hidden = !summary.open;
  lastVideo.hidden = summary.open || !summary.last;
  lastVideo.title = summary.last || '';
  followVideo.setAttribute('aria-pressed', summary.follow);
  videoMessage.textContent = summary.message;
}

function openVideo(how) {
  videoMessage.textContent = 'Opening…';
  how();
}

document.getElementById('open-video').onclick = () => root.classList.add('show-video');
document.getElementById('close-video-page').onclick = () => root.classList.remove('show-video');
pasteVideo.onclick = () => openVideo(() => pywebview.api.paste_video());
lastVideo.onclick = () => openVideo(() => pywebview.api.play_last_video());
closeVideo.onclick = () => pywebview.api.close_video();
followVideo.onclick = () => pywebview.api.toggle_follow();
