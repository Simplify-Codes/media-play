const api = {
  async importPath(path) {
    return req('/api/import', { method: 'POST', body: { path } });
  },
  systemStatus() {
    // Uma chamada por página; home.js e o modo celular usam o mesmo resultado.
    if (!this._system) this._system = req('/api/system');
    return this._system;
  },
  async importStatus(jobId) {
    return req(`/api/import/${jobId}`);
  },
  async activity() {
    return req('/api/activity');
  },
  async listCourses() {
    return req('/api/courses');
  },
  async getCourse(id) {
    return req(`/api/courses/${id}`);
  },
  async getVideo(id) {
    return req(`/api/videos/${id}`);
  },
  async processVideo(id) {
    return req(`/api/videos/${id}/process`, { method: 'POST' });
  },
  async dubVideo(id) {
    return req(`/api/videos/${id}/dub`, { method: 'POST' });
  },
  async getTranscript(id) {
    return req(`/api/videos/${id}/transcript`);
  },
  async saveProgress(id, position_sec, completed) {
    return req(`/api/videos/${id}/progress`, { method: 'POST', body: { position_sec, completed } });
  },
  async deleteCourse(id) {
    return req(`/api/courses/${id}`, { method: 'DELETE' });
  },
  async deleteSection(courseId, name) {
    return req(`/api/courses/${courseId}/section?name=${encodeURIComponent(name || '')}`, { method: 'DELETE' });
  },
  async deleteVideo(id) {
    return req(`/api/videos/${id}`, { method: 'DELETE' });
  },
};

async function req(url, { method = 'GET', body } = {}) {
  const resp = await fetch(url, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new Error(err.detail || 'Erro de requisição');
  }
  return resp.json();
}

function formatDuration(sec) {
  if (sec == null) return '--:--';
  sec = Math.round(sec);
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = sec % 60;
  const pad = (n) => String(n).padStart(2, '0');
  return h > 0 ? `${h}:${pad(m)}:${pad(s)}` : `${m}:${pad(s)}`;
}

const STATUS_LABEL = {
  pendente: 'pendente',
  na_fila: 'na fila',
  processando: 'processando',
  pronto: 'pronto',
  erro: 'erro',
};

// No celular (outro aparelho da rede) o app é só para assistir: esconde importar/remover.
api.systemStatus().then((status) => {
  if (!status.is_local) document.documentElement.classList.add('is-remote');
}).catch(() => {});
