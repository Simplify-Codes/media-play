// Modal de confirmação no visual do app (substitui o confirm() do navegador).
//
// confirmDialog({ title, message, details, confirmLabel, onConfirm })
//   onConfirm: função async opcional. Enquanto roda, o botão mostra "Removendo…";
//   se der erro, a mensagem aparece dentro do modal e ele continua aberto.
// Retorna uma Promise<boolean>: true se confirmou (e onConfirm terminou bem).
(function () {
  let dialog = null;

  function build() {
    dialog = document.createElement('dialog');
    dialog.className = 'modal';
    dialog.setAttribute('aria-labelledby', 'modal-title');
    dialog.innerHTML = `
      <form method="dialog" class="modal-box">
        <p class="eyebrow modal-kicker">Confirmar exclusão</p>
        <h2 class="modal-title" id="modal-title"></h2>
        <p class="modal-message"></p>
        <ul class="modal-details"></ul>
        <p class="modal-safe">Os arquivos de vídeo no seu computador <strong>não</strong> são apagados.</p>
        <p class="modal-error" role="alert" hidden></p>
        <div class="modal-actions">
          <button type="button" class="btn modal-cancel">Cancelar</button>
          <button type="submit" class="btn btn-danger modal-confirm"></button>
        </div>
      </form>
    `;
    document.body.appendChild(dialog);
    return dialog;
  }

  window.confirmDialog = function ({ title, message, details = [], confirmLabel = 'Remover', onConfirm } = {}) {
    const el = dialog || build();
    const form = el.querySelector('form');
    const cancelBtn = el.querySelector('.modal-cancel');
    const confirmBtn = el.querySelector('.modal-confirm');
    const errorEl = el.querySelector('.modal-error');
    const detailsEl = el.querySelector('.modal-details');

    el.querySelector('.modal-title').textContent = title;
    el.querySelector('.modal-message').textContent = message;
    detailsEl.innerHTML = '';
    for (const item of details) {
      const li = document.createElement('li');
      li.textContent = item;
      detailsEl.appendChild(li);
    }
    detailsEl.hidden = details.length === 0;
    confirmBtn.textContent = confirmLabel;
    confirmBtn.disabled = false;
    cancelBtn.disabled = false;
    errorEl.hidden = true;

    return new Promise((resolve) => {
      let busy = false;

      function finish(result) {
        form.removeEventListener('submit', onSubmit);
        cancelBtn.removeEventListener('click', onCancel);
        el.removeEventListener('cancel', onEsc);
        el.removeEventListener('click', onBackdrop);
        el.close();
        resolve(result);
      }

      async function onSubmit(event) {
        event.preventDefault();
        if (busy) return;
        if (!onConfirm) return finish(true);
        busy = true;
        confirmBtn.disabled = true;
        cancelBtn.disabled = true;
        confirmBtn.textContent = 'Removendo…';
        errorEl.hidden = true;
        try {
          await onConfirm();
          finish(true);
        } catch (err) {
          busy = false;
          confirmBtn.disabled = false;
          cancelBtn.disabled = false;
          confirmBtn.textContent = confirmLabel;
          errorEl.textContent = err.message || 'Não foi possível remover.';
          errorEl.hidden = false;
        }
      }
      const onCancel = () => { if (!busy) finish(false); };
      const onEsc = (event) => { event.preventDefault(); onCancel(); };
      // Clique fora da caixa (no fundo escuro) também cancela.
      const onBackdrop = (event) => { if (event.target === el) onCancel(); };

      form.addEventListener('submit', onSubmit);
      cancelBtn.addEventListener('click', onCancel);
      el.addEventListener('cancel', onEsc);
      el.addEventListener('click', onBackdrop);

      el.showModal();
      // Foco no "Cancelar": Enter sem querer não apaga nada.
      cancelBtn.focus();
    });
  };
})();
