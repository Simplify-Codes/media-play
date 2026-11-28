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
      <div class="meta"><span>${c.section_count ? `${c.section_count} módulo${c.section_count === 1 ? '' : 's'} · ` : ''}${c.video_count} aula${c.video_count === 1 ? '' : 's'}</span><span>${c.progress_pct}%</span></div>
      <div class="level-meter">${ticks}</div>
    `;
    card.querySelector('.card-delete').addEventListener('click', async (e) => {
      e.preventDefault();
      e.stopPropagation();
      const details = [plural(c.video_count, 'aula', 'aulas')];
      if (c.section_count) details.push(plural(c.section_count, 'módulo', 'módulos'));
      if (c.completed_count) details.push(`progresso de ${plural(c.completed_count, 'aula assistida', 'aulas assistidas')}`);
      const removed = await confirmDialog({
        title: `Remover "${c.name}"?`,
        message: 'O curso sai da biblioteca junto com as legendas, traduções e o progresso salvo:',
        details,
        confirmLabel: 'Remover curso',
        onConfirm: () => api.deleteCourse(c.id),
      });
      if (removed) await loadCourses();
    });
    grid.appendChild(card);
  }
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

const importStatus = document.getElementById('import-status');
const importButton = importForm.querySelector('button[type="submit"]');
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

function showImportStatus(html, state) {
  importStatus.innerHTML = html;
  importStatus.dataset.state = state;
  importStatus.hidden = false;
}

importForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const path = importPathInput.value.trim();
  if (!path) return;
  importError.hidden = true;
  importButton.disabled = true;
  importPathInput.disabled = true;
  showImportStatus('<span class="spinner"></span> Analisando pasta…', 'working');

  try {
    const { job_id: jobId } = await api.importPath(path);
    let job;
    for (;;) {
      job = await api.importStatus(jobId);
      if (job.state === 'scanning') {
        showImportStatus(
          `<span class="spinner"></span> Analisando pastas… ${plural(job.dirs_scanned, 'pasta', 'pastas')} · ${plural(job.videos_found, 'vídeo encontrado', 'vídeos encontrados')}`,
          'working',
        );
      } else if (job.state === 'saving') {
        showImportStatus(`<span class="spinner"></span> Adicionando ${plural(job.videos_found, 'aula', 'aulas')} à biblioteca…`, 'working');
      } else {
        break;
      }
      await sleep(300);
    }

    if (job.state === 'error') throw new Error(job.error);

    importPathInput.value = '';
    const modules = job.section_count ? ` em ${plural(job.section_count, 'módulo', 'módulos')}` : '';
    showImportStatus(
      `✓ <strong>${escapeHtml(job.course_name)}</strong> importado: ${plural(job.videos_found, 'aula', 'aulas')}${modules}. ` +
      'A transcrição já começou — acompanhe o progresso no canto da tela.',
      'done',
    );
    await loadCourses();
    window.mediaActivity?.refresh();
    setTimeout(() => { if (importStatus.dataset.state === 'done') importStatus.hidden = true; }, 8000);
  } catch (err) {
    importStatus.hidden = true;
    importError.textContent = err.message;
    importError.hidden = false;
  } finally {
    importButton.disabled = false;
    importPathInput.disabled = false;
  }
});

async function loadSystemStatus() {
  const panel = document.getElementById('setup-help');
  const list = document.getElementById('setup-status');
  const summary = document.getElementById('setup-summary');
  const hint = document.getElementById('setup-hint');

  let status;
  try {
    status = await api.systemStatus();
  } catch {
    summary.textContent = 'indisponível';
    return;
  }

  if (!status.is_local) {
    // No celular o painel de instalação não serve para nada.
    panel.hidden = true;
    return;
  }

  if (status.lan_url) {
    document.getElementById('lan-url').textContent = status.lan_url;
    const qr = document.getElementById('lan-qr');
    qr.src = '/api/lan-qr.svg';
    qr.onerror = () => { qr.hidden = true; };
    document.getElementById('lan-card').hidden = false;
  }

  const gpu = status.whisper_device === 'cuda';
  const items = [
    {
      ok: true,
      label: 'Transcrição (Whisper)',
      detail: gpu ? `Placa NVIDIA · modelo ${status.whisper_model}` : `Processador (CPU) · modelo ${status.whisper_model} · mais lento`,
    },
    {
      ok: status.ollama_ok,
      label: 'Tradutor (Ollama)',
      detail: status.ollama_ok ? 'Rodando' : 'Não respondeu — abra o Ollama pelo menu Iniciar',
    },
    {
      ok: status.ollama_model_ok,
      label: 'Modelo de tradução',
      detail: status.ollama_model_ok ? status.ollama_model : `${status.ollama_model} não foi baixado`,
    },
  ];

  list.innerHTML = items.map((item) => `
    <li class="${item.ok ? 'is-ok' : 'is-bad'}">
      <span class="setup-status-mark">${item.ok ? 'OK' : '!!'}</span>
      <strong>${escapeHtml(item.label)}</strong>
      <span>${escapeHtml(item.detail)}</span>
    </li>
  `).join('');

  const allOk = items.every((item) => item.ok);
  summary.textContent = allOk ? `tudo pronto · ${gpu ? 'GPU' : 'CPU'}` : 'precisa de atenção';
  hint.hidden = allOk;
  panel.open = !allOk;
}

loadSystemStatus();
loadCourses();
