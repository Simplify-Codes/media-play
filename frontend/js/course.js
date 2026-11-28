const params = new URLSearchParams(location.search);
const courseId = params.get('id');

const nameEl = document.getElementById('course-name');
const eyebrowEl = document.getElementById('course-eyebrow');
const listEl = document.getElementById('episode-list');
let reloadTimer = null;

async function load() {
  const course = await api.getCourse(courseId);
  nameEl.textContent = course.name;
  const sections = [];
  for (const v of course.videos) {
    const name = v.section || '';
    let group = sections[sections.length - 1];
    if (!group || group.name !== name) {
      group = { name, videos: [] };
      sections.push(group);
    }
    group.videos.push(v);
  }
  const hasModules = sections.some((s) => s.name);
  const moduleCount = sections.filter((s) => s.name).length;
  eyebrowEl.textContent = `Curso · ${hasModules ? `${moduleCount} módulo${moduleCount === 1 ? '' : 's'} · ` : ''}${course.videos.length} aula${course.videos.length === 1 ? '' : 's'}`;

  listEl.innerHTML = '';
  for (const section of sections) {
    if (hasModules) {
      const done = section.videos.filter((v) => v.completed).length;
      const header = document.createElement('div');
      header.className = 'section-header';
      header.innerHTML = `
        <span class="section-name">${escapeHtml(section.name || 'Aulas avulsas')}</span>
        <span class="section-meta">${done}/${section.videos.length} assistida${section.videos.length === 1 ? '' : 's'}</span>
        <button type="button" class="section-delete" title="Remover este módulo">Remover módulo</button>
      `;
      header.querySelector('.section-delete').addEventListener('click', () => removeSection(course, section));
      listEl.appendChild(header);
    }
    section.videos.forEach((v, i) => listEl.appendChild(renderRow(v, i)));
  }

  const stillWorking = course.videos.some(v => v.status === 'na_fila' || v.status === 'processando');
  clearTimeout(reloadTimer);
  if (stillWorking) reloadTimer = setTimeout(load, 4000);
}

async function removeSection(course, section) {
  const label = section.name || 'Aulas avulsas';
  const count = section.videos.length;
  const watched = section.videos.filter((v) => v.completed).length;
  const totalSec = section.videos.reduce((sum, v) => sum + (v.duration_sec || 0), 0);
  const isWholeCourse = count === course.videos.length;

  const details = [`${count} aula${count === 1 ? '' : 's'}`];
  if (totalSec) details.push(`Duração total: ${formatDuration(totalSec)}`);
  if (watched) details.push(`${watched} já assistida${watched === 1 ? '' : 's'}`);
  if (isWholeCourse) details.push('É o único módulo: o curso também sai da biblioteca');

  let result = null;
  const removed = await confirmDialog({
    title: `Remover o módulo "${label}"?`,
    message: 'Todas as aulas deste módulo saem do curso, junto com as legendas, traduções e o progresso salvo:',
    details,
    confirmLabel: 'Remover módulo',
    onConfirm: async () => { result = await api.deleteSection(course.id, section.name); },
  });
  if (!removed) return;
  if (result && result.course_deleted) {
    location.href = 'index.html';
    return;
  }
  await load();
}

function renderRow(v, i) {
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
    const details = [];
    if (v.section) details.push(`Módulo: ${v.section}`);
    if (v.duration_sec) details.push(`Duração: ${formatDuration(v.duration_sec)}`);
    if (v.completed) details.push('Já assistida');
    else if (v.position_sec > 0) details.push(`Parou em ${formatDuration(v.position_sec)}`);
    const removed = await confirmDialog({
      title: `Remover "${v.title}"?`,
      message: 'A aula sai do curso junto com a legenda, a tradução e o progresso salvo.',
      details,
      confirmLabel: 'Remover aula',
      onConfirm: () => api.deleteVideo(v.id),
    });
    if (removed) await load();
  });
  return row;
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
