const params = new URLSearchParams(location.search);
const courseId = params.get('id');

const nameEl = document.getElementById('course-name');
const eyebrowEl = document.getElementById('course-eyebrow');
const listEl = document.getElementById('episode-list');

async function load() {
  const course = await api.getCourse(courseId);
  nameEl.textContent = course.name;
  eyebrowEl.textContent = `Curso · ${course.videos.length} aula${course.videos.length === 1 ? '' : 's'}`;

  listEl.innerHTML = '';
  course.videos.forEach((v, i) => {
    const row = document.createElement('a');
    row.className = 'episode-row';
    row.href = v.status === 'pronto' ? `player.html?id=${v.id}&course=${courseId}` : '#';
    if (v.status !== 'pronto') row.style.cursor = 'default';

    row.innerHTML = `
      <span class="status-dot" data-status="${v.status}"></span>
      <span class="episode-idx">${String(i + 1).padStart(2, '0')}</span>
      <span class="episode-title">${escapeHtml(v.title)}</span>
      <span class="episode-status-label">${statusText(v)}</span>
      <span class="episode-duration">${v.duration_sec ? formatDuration(v.duration_sec) : '--:--'}</span>
      <button type="button" class="row-delete" title="Remover aula">&times;</button>
    `;
    row.querySelector('.row-delete').addEventListener('click', async (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (!confirm(`Remover a aula "${v.title}"? Isso apaga a transcrição e o progresso salvo (o arquivo de vídeo não é afetado).`)) return;
      await api.deleteVideo(v.id);
      await load();
    });
    listEl.appendChild(row);
  });

  const stillWorking = course.videos.some(v => v.status === 'na_fila' || v.status === 'processando');
  if (stillWorking) setTimeout(load, 4000);
}

function statusText(v) {
  if (v.status === 'pronto' && v.completed) return 'assistido';
  if (v.status === 'pronto' && v.position_sec > 0) return 'em andamento';
  if (v.status === 'erro') return 'erro';
  return STATUS_LABEL[v.status] || v.status;
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

load();
