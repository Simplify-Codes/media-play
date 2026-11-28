import queue
import threading
import time
import traceback

from . import db, dub_service, ollama_service, whisper_service

_job_queue: "queue.Queue[int]" = queue.Queue()
_worker_started = False
_worker_lock = threading.Lock()

# Progresso do lote atual (para o indicador no canto da tela). Um "lote" vai
# do primeiro vídeo enfileirado até a fila esvaziar.
_state_lock = threading.Lock()
_batch = {"total": 0, "done": 0}
_current = {"video_id": None, "phase": None, "progress_sec": 0.0, "duration": 0.0, "translate_started": None}

_dub_queue: "queue.Queue[int]" = queue.Queue()
_dub_worker_started = False
_dub_worker_lock = threading.Lock()


def enqueue(video_id: int):
    with db.get_conn() as conn:
        conn.execute("UPDATE videos SET status = 'na_fila', error = NULL WHERE id = ?", (video_id,))
    with _state_lock:
        if _job_queue.empty() and _current["video_id"] is None:
            _batch.update(total=0, done=0)
        _batch["total"] += 1
    _job_queue.put(video_id)
    _ensure_worker()


def enqueue_many(video_ids: list[int]):
    """Enfileira vários vídeos com uma única escrita no banco (import de pastas grandes)."""
    if not video_ids:
        return
    with db.get_conn() as conn:
        conn.executemany(
            "UPDATE videos SET status = 'na_fila', error = NULL WHERE id = ?",
            [(vid,) for vid in video_ids],
        )
    with _state_lock:
        if _job_queue.empty() and _current["video_id"] is None:
            _batch.update(total=0, done=0)
        _batch["total"] += len(video_ids)
    for vid in video_ids:
        _job_queue.put(vid)
    _ensure_worker()


def _set_current(**fields):
    with _state_lock:
        _current.update(fields)


def transcription_state() -> dict:
    with _state_lock:
        return {"batch_total": _batch["total"], "batch_done": _batch["done"], **_current}


def _ensure_worker():
    global _worker_started
    with _worker_lock:
        if not _worker_started:
            threading.Thread(target=_worker_loop, daemon=True).start()
            _worker_started = True


def _worker_loop():
    while True:
        video_id = _job_queue.get()
        _set_current(video_id=video_id, phase="starting", progress_sec=0.0, duration=0.0, translate_started=None)
        try:
            _process_video(video_id)
        except Exception as exc:  # keep worker alive across failures
            with db.get_conn() as conn:
                conn.execute(
                    "UPDATE videos SET status = 'erro', error = ? WHERE id = ?",
                    (f"{exc}\n{traceback.format_exc()}", video_id),
                )
        finally:
            with _state_lock:
                _batch["done"] += 1
                _current.update(video_id=None, phase=None, progress_sec=0.0, duration=0.0, translate_started=None)


def _process_video(video_id: int):
    with db.get_conn() as conn:
        row = conn.execute("SELECT file_path FROM videos WHERE id = ?", (video_id,)).fetchone()
    if row is None:
        return
    file_path = row["file_path"]

    with db.get_conn() as conn:
        conn.execute(
            "UPDATE videos SET status = 'processando', dub_status = NULL, dub_error = NULL WHERE id = ?",
            (video_id,),
        )
        conn.execute("DELETE FROM segments WHERE video_id = ?", (video_id,))

    # Na primeira vez o Whisper baixa e carrega o modelo, o que pode demorar.
    _set_current(phase="transcribing" if whisper_service.is_loaded() else "loading_model")
    gen, duration = whisper_service.transcribe(file_path)
    _set_current(phase="transcribing", duration=duration or 0.0)
    with db.get_conn() as conn:
        conn.execute("UPDATE videos SET duration_sec = ? WHERE id = ?", (duration, video_id))

    # Whisper (CPU) and Ollama (GPU) use different resources, so run them
    # concurrently instead of waiting on one before starting the other:
    # a producer thread feeds transcribed segments into a queue as soon as
    # each is ready, while this thread translates and saves the previous one.
    segment_queue: "queue.Queue" = queue.Queue(maxsize=8)
    stop_flag = threading.Event()
    producer_error: list[Exception] = []

    def produce():
        try:
            for item in gen:
                if stop_flag.is_set():
                    break
                segment_queue.put(item)
        except Exception as exc:
            producer_error.append(exc)
        finally:
            segment_queue.put(None)  # sentinel: no more segments

    threading.Thread(target=produce, daemon=True).start()

    previous_en = ""
    while True:
        item = segment_queue.get()
        if item is None:
            break
        idx, start, end, text_en = item

        with db.get_conn() as conn:
            still_exists = conn.execute("SELECT 1 FROM videos WHERE id = ?", (video_id,)).fetchone()
        if still_exists is None:
            stop_flag.set()
            return  # video was deleted while processing; stop early

        _set_current(translate_started=time.time())
        try:
            text_pt = ollama_service.translate(text_en, context_before=previous_en)
        finally:
            _set_current(translate_started=None)
        previous_en = text_en
        with db.get_conn() as conn:
            conn.execute(
                "INSERT INTO segments (video_id, idx, start_sec, end_sec, text_en, text_pt) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (video_id, idx, start, end, text_en, text_pt),
            )
        _set_current(progress_sec=end)

    if producer_error:
        raise producer_error[0]

    with db.get_conn() as conn:
        conn.execute(
            "UPDATE videos SET status = 'pronto', duration_sec = ? WHERE id = ?",
            (duration, video_id),
        )


def enqueue_dub(video_id: int):
    with db.get_conn() as conn:
        conn.execute("UPDATE videos SET dub_status = 'na_fila', dub_error = NULL WHERE id = ?", (video_id,))
    _dub_queue.put(video_id)
    _ensure_dub_worker()


def _ensure_dub_worker():
    global _dub_worker_started
    with _dub_worker_lock:
        if not _dub_worker_started:
            threading.Thread(target=_dub_worker_loop, daemon=True).start()
            _dub_worker_started = True


def _dub_worker_loop():
    while True:
        video_id = _dub_queue.get()
        try:
            _process_dub(video_id)
        except Exception as exc:  # keep worker alive across failures
            with db.get_conn() as conn:
                conn.execute(
                    "UPDATE videos SET dub_status = 'erro', dub_error = ? WHERE id = ?",
                    (f"{exc}\n{traceback.format_exc()}", video_id),
                )


def _process_dub(video_id: int):
    with db.get_conn() as conn:
        video = conn.execute(
            "SELECT id, duration_sec FROM videos WHERE id = ?", (video_id,)
        ).fetchone()
        if video is None:
            return
        segments = conn.execute(
            "SELECT start_sec, end_sec, text_pt FROM segments WHERE video_id = ? ORDER BY idx",
            (video_id,),
        ).fetchall()

    with db.get_conn() as conn:
        conn.execute(
            "UPDATE videos SET dub_status = 'processando', dub_progress_current = 0, "
            "dub_progress_total = ?, dub_started_at = ? WHERE id = ?",
            (len(segments), db.now(), video_id),
        )

    def on_progress(done: int, total: int):
        with db.get_conn() as conn:
            conn.execute(
                "UPDATE videos SET dub_progress_current = ?, dub_progress_total = ? WHERE id = ?",
                (done, total, video_id),
            )

    dub_service.build_dub_track(video_id, segments, video["duration_sec"] or 0, on_progress=on_progress)

    with db.get_conn() as conn:
        conn.execute("UPDATE videos SET dub_status = 'pronto' WHERE id = ?", (video_id,))
