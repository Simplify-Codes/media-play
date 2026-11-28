// Indicador fixo no canto da tela: mostra a transcrição/tradução e a dublagem em andamento.
(function () {
  const PHASE_LABEL = {
    starting: 'Preparando a aula…',
    loading_model: 'Carregando o modelo de transcrição (na primeira vez ele é baixado, pode levar alguns minutos)…',
    transcribing: 'Transcrevendo e traduzindo',
  };

  const el = document.createElement('aside');
  el.className = 'activity';
  el.hidden = true;
  el.setAttribute('aria-live', 'polite');
  el.innerHTML = `
    <button type="button" class="activity-pill" aria-expanded="false">
      <span class="spinner"></span>
      <span class="activity-pill-text"></span>
      <span class="activity-pill-pct"></span>
    </button>
    <div class="activity-bar"><span></span></div>
    <div class="activity-details" hidden></div>
  `;
  document.body.appendChild(el);

  const pill = el.querySelector('.activity-pill');
  const pillText = el.querySelector('.activity-pill-text');
  const pillPct = el.querySelector('.activity-pill-pct');
  const bar = el.querySelector('.activity-bar span');
  const details = el.querySelector('.activity-details');

  let expanded = false;
  try { expanded = localStorage.getItem('activity-expanded') === '1'; } catch { /* sem storage */ }

  function setExpanded(value) {
    expanded = value;
    details.hidden = !expanded;
    pill.setAttribute('aria-expanded', String(expanded));
    try { localStorage.setItem('activity-expanded', expanded ? '1' : '0'); } catch { /* sem storage */ }
  }
  pill.addEventListener('click', () => setExpanded(!expanded));
  setExpanded(expanded);

  const esc = (str) => {
    const div = document.createElement('div');
    div.textContent = str ?? '';
    return div.innerHTML;
  };
  const progress = (pct) => `<div class="activity-bar"><span style="width:${pct}%"></span></div>`;

  let wasActive = false;
  let timer = null;
  let doneTimer = null;

  function render(data) {
    const t = data.transcription;
    const d = data.dub;
    const active = Boolean(t || d);

    if (!active) {
      if (wasActive) {
        // Acabou: mostra "pronto" por alguns segundos e some.
        el.classList.add('is-done');
        pillText.textContent = 'Tudo pronto';
        pillPct.textContent = '✓';
        bar.style.width = '100%';
        details.innerHTML = '<p class="activity-line">As aulas já podem ser assistidas.</p>';
        clearTimeout(doneTimer);
        doneTimer = setTimeout(() => { el.hidden = true; }, 6000);
      }
      wasActive = false;
      return;
    }

    clearTimeout(doneTimer);
    el.classList.remove('is-done');
    el.hidden = false;
    wasActive = true;

    const blocks = [];
    if (t) {
      pillText.textContent = `Processando aula ${Math.min(t.done + 1, t.total)} de ${t.total}`;
      pillPct.textContent = `${t.pct}%`;
      bar.style.width = `${t.pct}%`;

      let current = '';
      if (t.current) {
        const c = t.current;
        current = `
          <a class="activity-title" href="course.html?id=${c.course_id}">${esc(c.course_name)} › ${esc(c.title)}</a>
          <p class="activity-line">${esc(PHASE_LABEL[c.phase] || 'Processando')}${c.phase === 'transcribing' ? ` · ${c.pct}%` : ''}</p>
          ${c.phase === 'transcribing' ? progress(c.pct) : ''}
          ${c.waiting_translation_sec >= 15 ? `
            <p class="activity-line activity-warn">Aguardando o tradutor (Ollama) há ${c.waiting_translation_sec} s.
            Na primeira frase ele carrega o modelo; se demorar muito, feche jogos ou programas que usam a placa de vídeo.</p>` : ''}
        `;
      }
      blocks.push(`
        <section>
          <p class="activity-kicker">Legendas · ${t.done} de ${t.total} prontas</p>
          ${current}
        </section>
      `);
    }

    if (d) {
      if (!t) {
        pillText.textContent = 'Gerando dublagem';
        pillPct.textContent = d.current ? `${d.current.pct}%` : '…';
        bar.style.width = `${d.current ? d.current.pct : 0}%`;
      }
      const waiting = d.queued ? ` · ${d.queued} na fila` : '';
      blocks.push(`
        <section>
          <p class="activity-kicker">Dublagem${waiting}</p>
          ${d.current ? `
            <a class="activity-title" href="player.html?id=${d.current.id}&course=${d.current.course_id}">${esc(d.current.title)}</a>
            <p class="activity-line">Gerando voz em português · ${d.current.pct}%</p>
            ${progress(d.current.pct)}
          ` : '<p class="activity-line">Aguardando…</p>'}
        </section>
      `);
    }
    details.innerHTML = blocks.join('');
  }

  async function refresh() {
    clearTimeout(timer);
    try {
      render(await api.activity());
    } catch { /* servidor fora do ar: tenta de novo depois */ }
    timer = setTimeout(refresh, wasActive ? 1500 : 5000);
  }

  window.mediaActivity = { refresh };
  refresh();
})();
