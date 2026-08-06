const params = new URLSearchParams(location.search);
const videoId = params.get('id');
const courseId = params.get('course');

const videoEl = document.getElementById('video');
const dubAudioEl = document.getElementById('dub-audio');
const videoStage = document.getElementById('video-stage');
const titleEl = document.getElementById('video-title');
const backEl = document.getElementById('course-back');
const subEn = document.getElementById('sub-en');
const subPt = document.getElementById('sub-pt');
const transcriptScroll = document.getElementById('transcript-scroll');
const loadingEl = document.getElementById('player-loading');
const errorEl = document.getElementById('player-error');
const badgeEl = document.getElementById('video-badge');
const audioStatusEl = document.getElementById('audio-status');
const playBtn = document.getElementById('play-btn');
const seekInput = document.getElementById('seek-input');
const currentTimeEl = document.getElementById('current-time');
const durationEl = document.getElementById('duration-time');
const muteBtn = document.getElementById('mute-btn');
const volumeInput = document.getElementById('volume-input');
const speedBtn = document.getElementById('speed-btn');
const fullscreenBtn = document.getElementById('fullscreen-btn');
const dubBtn = document.getElementById('dub-btn');

let segments = [];
let activeIdx = -1;
let lineEls = [];
let videoData = null;
let dubReady = false;
let dubActive = false;
let isMuted = false;
let lastVolume = 1;
let playbackRate = 1;
let saveTimer = null;

async function init() {
  if (courseId) backEl.href = `course.html?id=${encodeURIComponent(courseId)}`;

  try {
    videoData = await api.getVideo(videoId);
    titleEl.textContent = videoData.title;
    videoEl.src = `/api/videos/${videoId}/stream`;

    segments = await api.getTranscript(videoId);
    renderTranscript();
    bindPlayerEvents();
    setupDub(videoData);
  } catch (err) {
    showError(err.message || 'Não foi possível carregar esta aula.');
  }
}

function bindPlayerEvents() {
  videoEl.addEventListener('loadedmetadata', onLoadedMetadata);
  videoEl.addEventListener('canplay', () => setLoading(false));
  videoEl.addEventListener('waiting', () => setLoading(true, 'Bufferizando…'));
  videoEl.addEventListener('playing', () => setLoading(false));
  videoEl.addEventListener('error', () => showError('Não foi possível reproduzir o vídeo. Verifique se o arquivo ainda está disponível.'));
  videoEl.addEventListener('timeupdate', onTimeUpdate);
  videoEl.addEventListener('play', onVideoPlay);
  videoEl.addEventListener('pause', onVideoPause);
  videoEl.addEventListener('ended', onVideoEnded);
  videoEl.addEventListener('seeking', () => syncDubAudio(true));
  videoEl.addEventListener('ratechange', () => {
    playbackRate = videoEl.playbackRate;
    dubAudioEl.playbackRate = playbackRate;
    speedBtn.textContent = `${playbackRate}×`;
  });
  videoEl.addEventListener('volumechange', updateMuteButton);

  dubAudioEl.addEventListener('canplay', () => {
    dubReady = true;
    updateAudioUi();
  });
  dubAudioEl.addEventListener('error', () => {
    dubReady = false;
    if (dubActive) setDubActive(false);
    audioStatusEl.textContent = 'Dublagem indisponível';
    dubBtn.textContent = 'Tentar novamente';
    dubBtn.disabled = false;
  });

  playBtn.addEventListener('click', togglePlay);
  videoEl.addEventListener('click', togglePlay);
  seekInput.addEventListener('input', () => setCurrentTime(Number(seekInput.value)));
  volumeInput.addEventListener('input', () => setVolume(Number(volumeInput.value)));
  muteBtn.addEventListener('click', toggleMute);
  speedBtn.addEventListener('click', cycleSpeed);
  fullscreenBtn.addEventListener('click', toggleFullscreen);
  dubBtn.addEventListener('click', onDubClick);

  document.addEventListener('keydown', onKeydown);
  document.getElementById('font-plus').addEventListener('click', () => setSubSize(subSize + 2));
  document.getElementById('font-minus').addEventListener('click', () => setSubSize(subSize - 2));
  document.getElementById('toggle-en').addEventListener('click', toggleEnglish);
  document.getElementById('toggle-bg').addEventListener('click', toggleSubtitleBackground);
}

function onLoadedMetadata() {
  const duration = Number.isFinite(videoEl.duration) ? videoEl.duration : (videoData?.duration_sec || 0);
  seekInput.max = duration;
  durationEl.textContent = formatTimecode(duration);
  if (videoData?.position_sec > 0 && videoData.position_sec < duration - 2) {
    videoEl.currentTime = videoData.position_sec;
  }
  updateProgressUi();
}

function renderTranscript() {
  transcriptScroll.innerHTML = '';
  lineEls = segments.map((seg) => {
    const btn = document.createElement('button');
    btn.className = 'transcript-line';
    btn.type = 'button';
    btn.innerHTML = `
      <span class="tc">${formatTimecode(seg.start_sec)}</span>
      <span class="en">${escapeHtml(seg.text_en)}</span>
      <span class="pt">${escapeHtml(seg.text_pt || '')}</span>
    `;
    btn.addEventListener('click', () => {
      setCurrentTime(seg.start_sec);
      playVideo();
    });
    transcriptScroll.appendChild(btn);
    return btn;
  });
}

function onTimeUpdate() {
  updateProgressUi();
  syncDubAudio();

  const idx = findSegmentIndex(videoEl.currentTime);
  if (idx === activeIdx) return;
  activeIdx = idx;
  lineEls.forEach((el, i) => el.classList.toggle('active', i === idx));

  if (idx >= 0) {
    const seg = segments[idx];
    subEn.textContent = seg.text_en;
    subPt.textContent = seg.text_pt || '';
    lineEls[idx].scrollIntoView({ block: 'center', behavior: 'smooth' });
  } else {
    subEn.textContent = '';
    subPt.textContent = '';
  }
}

function updateProgressUi() {
  const current = Number.isFinite(videoEl.currentTime) ? videoEl.currentTime : 0;
  seekInput.value = current;
  currentTimeEl.textContent = formatTimecode(current);
  playBtn.textContent = videoEl.paused ? '▶' : 'Ⅱ';
  playBtn.title = videoEl.paused ? 'Reproduzir (espaço)' : 'Pausar (espaço)';
  playBtn.setAttribute('aria-label', videoEl.paused ? 'Reproduzir' : 'Pausar');
}

function togglePlay() {
  if (videoEl.paused) playVideo();
  else videoEl.pause();
}

async function playVideo() {
  try {
    if (dubActive) syncDubAudio(true);
    await videoEl.play();
    if (dubActive) await dubAudioEl.play();
  } catch (err) {
    showError('O navegador bloqueou a reprodução. Clique novamente no botão play.');
  }
}

function onVideoPlay() {
  updateProgressUi();
  if (dubActive) {
    syncDubAudio(true);
    dubAudioEl.play().catch(() => {});
  }
}

function onVideoPause() {
  updateProgressUi();
  dubAudioEl.pause();
  saveProgress(false);
}

function onVideoEnded() {
  dubAudioEl.pause();
  saveProgress(true);
  updateProgressUi();
}

function setCurrentTime(value) {
  if (!Number.isFinite(value)) return;
  videoEl.currentTime = Math.max(0, Math.min(value, videoEl.duration || value));
  syncDubAudio(true);
  updateProgressUi();
}

function syncDubAudio(force = false) {
  if (!dubActive || dubAudioEl.readyState < 2) return;
  const drift = Math.abs(dubAudioEl.currentTime - videoEl.currentTime);
  if (force || drift > 0.12) dubAudioEl.currentTime = videoEl.currentTime;
}

function setVolume(value) {
  const volume = Math.max(0, Math.min(1, value));
  lastVolume = volume || lastVolume;
  isMuted = volume === 0;
  videoEl.volume = volume;
  dubAudioEl.volume = volume;
  volumeInput.value = volume;
  updateMuteButton();
}

function toggleMute() {
  if (isMuted || videoEl.volume === 0) {
    isMuted = false;
    setVolume(lastVolume || 1);
  } else {
    lastVolume = videoEl.volume;
    isMuted = true;
    videoEl.volume = 0;
    dubAudioEl.volume = 0;
    volumeInput.value = 0;
    updateMuteButton();
  }
}

function updateMuteButton() {
  const muted = isMuted || videoEl.volume === 0;
  muteBtn.textContent = muted ? 'MUT' : 'VOL';
  muteBtn.classList.toggle('active', muted);
  muteBtn.setAttribute('aria-label', muted ? 'Ativar som' : 'Silenciar');
}

function cycleSpeed() {
  const speeds = [1, 1.25, 1.5, 0.75];
  const next = speeds[(speeds.indexOf(playbackRate) + 1) % speeds.length];
  videoEl.playbackRate = next;
  dubAudioEl.playbackRate = next;
  speedBtn.textContent = `${next}×`;
}

async function toggleFullscreen() {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await videoStage.requestFullscreen();
  } catch (_) {
    // Fullscreen is optional; the player remains usable when the browser refuses it.
  }
}

function onKeydown(event) {
  if (['INPUT', 'TEXTAREA', 'BUTTON'].includes(document.activeElement?.tagName)) return;
  if (event.key === ' ') { event.preventDefault(); togglePlay(); }
  if (event.key.toLowerCase() === 'm') toggleMute();
  if (event.key.toLowerCase() === 'f') toggleFullscreen();
  if (event.key === 'ArrowLeft') setCurrentTime(videoEl.currentTime - 5);
  if (event.key === 'ArrowRight') setCurrentTime(videoEl.currentTime + 5);
}

// ---------- subtitles ----------

let subSize = 14;
let enVisible = true;
let bgOn = true;

function setSubSize(value) {
  subSize = Math.max(10, Math.min(28, value));
  document.documentElement.style.setProperty('--sub-size', `${subSize}px`);
}

function toggleEnglish() {
  enVisible = !enVisible;
  subEn.style.display = enVisible ? '' : 'none';
  document.getElementById('toggle-en').classList.toggle('active', !enVisible);
}

function toggleSubtitleBackground() {
  bgOn = !bgOn;
  document.documentElement.style.setProperty('--sub-bg', bgOn ? '0.55' : '0');
  document.getElementById('toggle-bg').classList.toggle('active', !bgOn);
}

// ---------- dublagem ----------

function setupDub(video) {
  const status = video.dub_status;
  if (status === 'pronto') {
    dubReady = false;
    dubAudioEl.src = `/api/videos/${videoId}/dub-audio`;
    dubAudioEl.load();
    dubBtn.textContent = 'Carregando dublagem…';
    dubBtn.disabled = true;
    audioStatusEl.textContent = 'Preparando áudio em português…';
    return;
  }

  dubReady = false;
  if (status === 'na_fila' || status === 'processando') {
    dubBtn.textContent = status === 'na_fila' ? 'Na fila…' : dubProgressLabel(video);
    dubBtn.disabled = true;
    audioStatusEl.textContent = 'Dublagem em preparação';
    setTimeout(refreshDubStatus, 3000);
  } else if (status === 'erro') {
    dubBtn.textContent = 'Tentar dublagem';
    dubBtn.disabled = false;
    audioStatusEl.textContent = 'A dublagem encontrou um erro';
  } else {
    dubBtn.textContent = 'Gerar dublagem';
    dubBtn.disabled = false;
    audioStatusEl.textContent = 'Dublagem ainda não gerada';
  }
}

function updateAudioUi() {
  if (!dubReady) return;
  dubBtn.disabled = false;
  dubBtn.textContent = dubActive ? 'Dublagem ativa' : 'Ativar dublagem';
  audioStatusEl.textContent = dubActive ? 'Dublagem em português' : 'Áudio original';
  badgeEl.hidden = !dubActive;
  badgeEl.textContent = dubActive ? 'Dublagem PT-BR' : 'Áudio original';
  dubBtn.classList.toggle('active', dubActive);
}

function setDubActive(active) {
  dubActive = active && dubReady;
  videoEl.muted = dubActive || isMuted;
  dubAudioEl.playbackRate = videoEl.playbackRate;
  dubAudioEl.volume = isMuted ? 0 : videoEl.volume;
  syncDubAudio(true);
  if (dubActive && !videoEl.paused) dubAudioEl.play().catch(() => {});
  else dubAudioEl.pause();
  updateAudioUi();
}

async function onDubClick() {
  if (dubReady) {
    setDubActive(!dubActive);
    return;
  }

  dubBtn.disabled = true;
  dubBtn.textContent = 'Enviando…';
  try {
    await api.dubVideo(videoId);
    audioStatusEl.textContent = 'Dublagem em preparação';
    setTimeout(refreshDubStatus, 2500);
  } catch (err) {
    dubBtn.disabled = false;
    dubBtn.textContent = 'Tentar dublagem';
    audioStatusEl.textContent = err.message;
  }
}

async function refreshDubStatus() {
  try {
    const video = await api.getVideo(videoId);
    videoData = video;
    setupDub(video);
  } catch (_) {
    setTimeout(refreshDubStatus, 4000);
  }
}

function dubProgressLabel(video) {
  const current = video.dub_progress_current;
  const total = video.dub_progress_total;
  if (!total) return 'Dublando…';
  const pct = Math.min(100, Math.round((100 * current) / total));
  return `Dublando… ${pct}%`;
}

// ---------- progress and helpers ----------

function saveProgress(completed) {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    api.saveProgress(videoId, videoEl.currentTime || 0, completed).catch(() => {});
  }, 150);
}

function findSegmentIndex(time) {
  for (let i = 0; i < segments.length; i++) {
    if (time >= segments[i].start_sec && time <= segments[i].end_sec) return i;
  }
  return -1;
}

function setLoading(visible, message = 'Carregando vídeo…') {
  loadingEl.textContent = message;
  loadingEl.hidden = !visible;
}

function showError(message) {
  setLoading(false);
  errorEl.textContent = message;
  errorEl.hidden = false;
}

function formatTimecode(sec) {
  if (!Number.isFinite(sec)) return '00:00';
  sec = Math.max(0, Math.floor(sec));
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = sec % 60;
  return h > 0
    ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
    : `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str || '';
  return div.innerHTML;
}

init();
