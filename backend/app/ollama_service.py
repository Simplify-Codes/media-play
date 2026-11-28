import time

import httpx

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen3.5:latest"
REQUEST_TIMEOUT_SEC = 180
MAX_ATTEMPTS = 3

SYSTEM_PROMPT = (
    "You are translating subtitles for a video editing tutorial into natural Brazilian "
    "Portuguese. Keep video-editing terms accurate: clip = trecho/clipe de vídeo, cut = corte, "
    "trim = aparar, footage = material filmado, timeline = linha do tempo, render = renderizar, "
    "export = exportar, keyframe = quadro-chave, layer = camada, transition = transição. "
    "Output ONLY the translation, nothing else."
)


def translate(text_en: str, context_before: str = "") -> str:
    if not text_en.strip():
        return ""
    context_block = (
        f'Previous subtitle line in English (context only, already translated elsewhere, '
        f'do NOT translate or repeat it): "{context_before}"\n\n'
        f"Now translate ONLY the line below to Brazilian Portuguese. Do not repeat or "
        f"translate the previous line above. Output just the translation of the line "
        f"below and nothing else.\n\n"
        if context_before
        else ""
    )
    prompt = f'{SYSTEM_PROMPT}\n\n{context_block}Line: "{text_en}"\nTranslation:'
    payload = {"model": MODEL, "prompt": prompt, "stream": False, "think": False, "options": {"temperature": 0.2}}
    # A primeira chamada pode esperar o Ollama carregar o modelo na GPU (lento
    # se a placa estiver ocupada com jogos etc.). Em vez de perder a aula
    # inteira por uma frase, espera mais e tenta de novo.
    last_error: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            with httpx.Client(timeout=httpx.Timeout(REQUEST_TIMEOUT_SEC, connect=10)) as client:
                resp = client.post(OLLAMA_URL, json=payload)
                resp.raise_for_status()
                return resp.json()["response"].strip().strip('"')
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_error = exc
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(
        f"O Ollama não respondeu depois de {MAX_ATTEMPTS} tentativas ({last_error}). "
        "Verifique se ele está aberto e se a placa de vídeo não está ocupada (jogos, renderização)."
    )
