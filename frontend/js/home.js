const grid = document.getElementById('course-grid');
const emptyState = document.getElementById('empty-state');
const importForm = document.getElementById('import-form');
const importPathInput = document.getElementById('import-path');
const importError = document.getElementById('import-error');

async function loadCourses() {
  const courses = await api.listCourses();
  grid.innerHTML = '';
  emptyState.hidden = courses.length > 0;

  for (const c of courses) {
    const state = c.progress_pct >= 100 ? 'done' : c.progress_pct > 0 ? 'in-progress' : 'new';
    const filled = Math.round((c.progress_pct / 100) * 10);

    const ticks = Array.from({ length: 10 }, (_, i) =>
      `<span class="${i < filled ? 'on' : ''}"></span>`
    ).join('');

    const card = document.createElement('a');
    card.className = 'course-card';
    card.href = `course.html?id=${c.id}`;
    card.dataset.state = state;
    card.innerHTML = `
      <button type="button" class="card-delete" title="Remover curso">&times;</button>
      <div class="name">${escapeHtml(c.name)}</div>
      <div class="meta"><span>${c.video_count} aula${c.video_count === 1 ? '' : 's'}</span><span>${c.progress_pct}%</span></div>
      <div class="level-meter">${ticks}</div>
    `;
    card.querySelector('.card-delete').addEventListener('click', async (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (!confirm(`Remover o curso "${c.name}"? Isso apaga as transcrições e o progresso salvo (os arquivos de vídeo não são afetados).`)) return;
      await api.deleteCourse(c.id);
      await loadCourses();
    });
    grid.appendChild(card);
  }
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

importForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const path = importPathInput.value.trim();
  if (!path) return;
  importError.hidden = true;
  try {
    await api.importPath(path);
    importPathInput.value = '';
    await loadCourses();
  } catch (err) {
    importError.textContent = err.message;
    importError.hidden = false;
  }
});

const setupChoices = document.querySelectorAll('[data-setup-mode]');
const setupPanels = document.querySelectorAll('[data-setup-panel]');

setupChoices.forEach((choice) => {
  choice.addEventListener('click', () => {
    const mode = choice.dataset.setupMode;
    setupChoices.forEach((item) => {
      const active = item === choice;
      item.classList.toggle('is-active', active);
      item.setAttribute('aria-selected', String(active));
    });
    setupPanels.forEach((panel) => {
      panel.hidden = panel.dataset.setupPanel !== mode;
    });
  });
});

loadCourses();
