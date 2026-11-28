import mimetypes
import re
import threading
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import httpx

from . import db, dub_service, network, ollama_service, pipeline, whisper_service
from .scanner import find_videos, is_video, title_from_filename

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"

app = FastAPI(title="media_play")


@app.on_event("startup")
def on_startup():
    db.init_db()
    with db.get_conn() as conn:
        pending = conn.execute(
            "SELECT id FROM videos WHERE status IN ('na_fila', 'processando')"
        ).fetchall()
        pending_dubs = conn.execute(
            "SELECT id FROM videos WHERE dub_status IN ('na_fila', 'processando')"
        ).fetchall()
    for row in pending:
        pipeline.enqueue(row["id"])
    for row in pending_dubs:
        pipeline.enqueue_dub(row["id"])


# ---------- schemas ----------

class ImportRequest(BaseModel):
    path: str


class ProgressRequest(BaseModel):
    position_sec: float
    completed: bool = False


# ---------- system ----------

def _require_local(request: Request) -> None:
    """Importar e remover só pelo próprio PC: no celular o app é para assistir."""
    if not network.is_local_client(request.client.host if request.client else None):
        raise HTTPException(403, "Essa ação só pode ser feita no computador onde o media//play está rodando.")


@app.get("/api/lan-qr.svg")
def lan_qr():
    url = network.lan_url()
    if not url:
        raise HTTPException(404, "Acesso pela rede local desativado.")
    try:
        import segno
    except ImportError:
        raise HTTPException(404, "QR code indisponível (rode instalar.cmd de novo).")
    svg = segno.make(url, error="m").svg_inline(scale=5, border=2, dark="#14161a", light="#ffffff")
    return Response(svg, media_type="image/svg+xml")


@app.get("/api/system")
def system_status(request: Request):
    ollama_ok = False
    model_ok = False
    try:
        resp = httpx.get("http://127.0.0.1:11434/api/tags", timeout=3)
        resp.raise_for_status()
        ollama_ok = True
        names = {m.get("name") for m in resp.json().get("models", [])}
        model_ok = ollama_service.MODEL in names
    except (httpx.HTTPError, ValueError):
        pass
    return {
        "is_local": network.is_local_client(request.client.host if request.client else None),
        "lan_url": network.lan_url(),
        "whisper_device": whisper_service.WHISPER_DEVICE,
        "whisper_model": whisper_service.WHISPER_MODEL,
        "ollama_ok": ollama_ok,
        "ollama_model": ollama_service.MODEL,
        "ollama_model_ok": model_ok,
    }


# ---------- courses ----------

_import_jobs: dict[str, dict] = {}
_import_jobs_lock = threading.Lock()


def _run_import(job: dict, path: Path) -> None:
    def on_scan(dirs: int, videos: int) -> None:
        job.update(dirs_scanned=dirs, videos_found=videos)

    try:
        if path.is_dir():
            videos = find_videos(path, on_progress=on_scan)
            if not videos:
                raise ValueError("Nenhum vídeo encontrado nessa pasta nem nas subpastas.")
            course_name = path.name
            folder = path
        else:
            videos = [(path, "")]
            course_name = title_from_filename(path)
            folder = path.parent
        job.update(state="saving", videos_found=len(videos))

        with db.get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO courses (name, folder_path, created_at) VALUES (?, ?, ?)",
                (course_name, str(folder), db.now()),
            )
            course_id = cur.lastrowid
            video_ids = []
            for i, (v, section) in enumerate(videos):
                cur = conn.execute(
                    "INSERT INTO videos (course_id, file_path, title, order_index, section) VALUES (?, ?, ?, ?, ?)",
                    (course_id, str(v), title_from_filename(v), i, section),
                )
                video_ids.append(cur.lastrowid)

        pipeline.enqueue_many(video_ids)
        job.update(
            state="done",
            course_id=course_id,
            course_name=course_name,
            section_count=len({section for _, section in videos if section}),
        )
    except Exception as exc:
        job.update(state="error", error=str(exc))


@app.post("/api/import")
def import_path(body: ImportRequest, request: Request):
    """Começa a importar em segundo plano; o progresso sai em GET /api/import/{job_id}."""
    _require_local(request)
    path = Path(body.path.strip().strip('"'))
    if not body.path.strip() or not path.exists():
        raise HTTPException(400, f"Caminho não encontrado: {body.path}")
    if path.is_file() and not is_video(path):
        raise HTTPException(400, "Esse arquivo não é um vídeo suportado (.mp4, .mkv, .avi, .mov, .webm, .m4v).")

    job = {
        "id": uuid.uuid4().hex,
        "state": "scanning",
        "path": str(path),
        "dirs_scanned": 0,
        "videos_found": 0,
    }
    with _import_jobs_lock:
        _import_jobs[job["id"]] = job
        # Guarda só os mais recentes; o front consulta só o último.
        for old_id in list(_import_jobs)[:-20]:
            del _import_jobs[old_id]
    threading.Thread(target=_run_import, args=(job, path), daemon=True).start()
    return {"job_id": job["id"]}


@app.get("/api/import/{job_id}")
def import_status(job_id: str):
    job = _import_jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "Importação não encontrada.")
    return dict(job)


@app.get("/api/activity")
def activity():
    """Resumo do que está sendo processado agora, para o indicador no canto da tela."""
    state = pipeline.transcription_state()
    transcription = None
    if state["video_id"] is not None or state["batch_done"] < state["batch_total"]:
        current = None
        if state["video_id"] is not None:
            with db.get_conn() as conn:
                row = conn.execute(
                    "SELECT v.id, v.title, v.course_id, c.name AS course_name FROM videos v "
                    "JOIN courses c ON c.id = v.course_id WHERE v.id = ?",
                    (state["video_id"],),
                ).fetchone()
            duration = state["duration"]
            pct = min(99, round(100 * state["progress_sec"] / duration)) if duration else 0
            started = state["translate_started"]
            waiting = round(time.time() - started) if started else 0
            if row:
                current = {**dict(row), "phase": state["phase"], "pct": pct, "waiting_translation_sec": waiting}
        total = state["batch_total"]
        current_fraction = (current["pct"] / 100) if current else 0
        transcription = {
            "done": state["batch_done"],
            "total": total,
            "pct": min(99, round(100 * (state["batch_done"] + current_fraction) / total)) if total else 0,
            "current": current,
        }

    with db.get_conn() as conn:
        dub_row = conn.execute(
            "SELECT v.id, v.title, v.course_id, v.dub_progress_current, v.dub_progress_total "
            "FROM videos v WHERE v.dub_status = 'processando' LIMIT 1"
        ).fetchone()
        dub_queued = conn.execute("SELECT COUNT(*) FROM videos WHERE dub_status = 'na_fila'").fetchone()[0]
    dub = None
    if dub_row or dub_queued:
        dub = {"queued": dub_queued, "current": None}
        if dub_row:
            total = dub_row["dub_progress_total"] or 0
            dub["current"] = {
                "id": dub_row["id"],
                "title": dub_row["title"],
                "course_id": dub_row["course_id"],
                "pct": round(100 * (dub_row["dub_progress_current"] or 0) / total) if total else 0,
            }

    return {"transcription": transcription, "dub": dub}


@app.get("/api/courses")
def list_courses():
    with db.get_conn() as conn:
        courses = conn.execute("SELECT * FROM courses ORDER BY created_at DESC").fetchall()
        result = []
        for c in courses:
            videos = conn.execute(
                "SELECT v.*, p.position_sec, p.completed FROM videos v "
                "LEFT JOIN progress p ON p.video_id = v.id WHERE v.course_id = ?",
                (c["id"],),
            ).fetchall()
            total = len(videos)
            done = sum(1 for v in videos if v["completed"])
            result.append({
                "id": c["id"],
                "name": c["name"],
                "section_count": len({v["section"] for v in videos if v["section"]}),
                "video_count": total,
                "completed_count": done,
                "progress_pct": round(100 * done / total) if total else 0,
            })
    return result


@app.get("/api/courses/{course_id}")
def get_course(course_id: int):
    with db.get_conn() as conn:
        course = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
        if course is None:
            raise HTTPException(404, "Curso não encontrado")
        videos = conn.execute(
            "SELECT v.*, COALESCE(p.position_sec, 0) AS position_sec, COALESCE(p.completed, 0) AS completed "
            "FROM videos v LEFT JOIN progress p ON p.video_id = v.id "
            "WHERE v.course_id = ? ORDER BY v.order_index",
            (course_id,),
        ).fetchall()
    return {
        "id": course["id"],
        "name": course["name"],
        "videos": [dict(v) for v in videos],
    }


@app.delete("/api/courses/{course_id}")
def delete_course(course_id: int, request: Request):
    _require_local(request)
    with db.get_conn() as conn:
        cur = conn.execute("DELETE FROM courses WHERE id = ?", (course_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Curso não encontrado")
    return {"ok": True}


@app.delete("/api/courses/{course_id}/section")
def delete_section(course_id: int, request: Request, name: str = ""):
    """Remove todas as aulas de um módulo (nome exato; "" = aulas avulsas da raiz).

    O nome vai na query (?name=...) porque pode conter "/" (submódulos).
    Se o curso ficar vazio, ele também é removido.
    """
    _require_local(request)
    with db.get_conn() as conn:
        if conn.execute("SELECT 1 FROM courses WHERE id = ?", (course_id,)).fetchone() is None:
            raise HTTPException(404, "Curso não encontrado")
        cur = conn.execute("DELETE FROM videos WHERE course_id = ? AND section = ?", (course_id, name))
        if cur.rowcount == 0:
            raise HTTPException(404, "Módulo não encontrado")
        remaining = conn.execute("SELECT COUNT(*) FROM videos WHERE course_id = ?", (course_id,)).fetchone()[0]
        if remaining == 0:
            conn.execute("DELETE FROM courses WHERE id = ?", (course_id,))
    return {"ok": True, "removed": cur.rowcount, "course_deleted": remaining == 0}


@app.delete("/api/videos/{video_id}")
def delete_video(video_id: int, request: Request):
    _require_local(request)
    with db.get_conn() as conn:
        cur = conn.execute("DELETE FROM videos WHERE id = ?", (video_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Vídeo não encontrado")
    return {"ok": True}


# ---------- videos ----------

@app.get("/api/videos/{video_id}")
def get_video(video_id: int):
    with db.get_conn() as conn:
        video = conn.execute("SELECT * FROM videos WHERE id = ?", (video_id,)).fetchone()
        if video is None:
            raise HTTPException(404, "Vídeo não encontrado")
        progress = conn.execute(
            "SELECT * FROM progress WHERE video_id = ?", (video_id,)
        ).fetchone()
    result = dict(video)
    result["position_sec"] = progress["position_sec"] if progress else 0
    result["completed"] = bool(progress["completed"]) if progress else False
    return result


@app.post("/api/videos/{video_id}/process")
def process_video(video_id: int):
    with db.get_conn() as conn:
        video = conn.execute("SELECT id FROM videos WHERE id = ?", (video_id,)).fetchone()
        if video is None:
            raise HTTPException(404, "Vídeo não encontrado")
    pipeline.enqueue(video_id)
    return {"status": "na_fila"}


@app.post("/api/videos/{video_id}/dub")
def dub_video(video_id: int):
    with db.get_conn() as conn:
        video = conn.execute("SELECT status FROM videos WHERE id = ?", (video_id,)).fetchone()
        if video is None:
            raise HTTPException(404, "Vídeo não encontrado")
        if video["status"] != "pronto":
            raise HTTPException(400, "O vídeo precisa estar com a legenda pronta antes de dublar.")
    pipeline.enqueue_dub(video_id)
    return {"dub_status": "na_fila"}


@app.get("/api/videos/{video_id}/transcript")
def get_transcript(video_id: int):
    with db.get_conn() as conn:
        segments = conn.execute(
            "SELECT idx, start_sec, end_sec, text_en, text_pt FROM segments "
            "WHERE video_id = ? ORDER BY idx",
            (video_id,),
        ).fetchall()
    return [dict(s) for s in segments]


@app.post("/api/videos/{video_id}/progress")
def save_progress(video_id: int, body: ProgressRequest):
    with db.get_conn() as conn:
        conn.execute(
            "INSERT INTO progress (video_id, position_sec, completed, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(video_id) DO UPDATE SET position_sec = excluded.position_sec, "
            "completed = excluded.completed, updated_at = excluded.updated_at",
            (video_id, body.position_sec, int(body.completed), db.now()),
        )
    return {"ok": True}


RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")


@app.get("/api/videos/{video_id}/stream")
def stream_video(video_id: int, request: Request):
    with db.get_conn() as conn:
        video = conn.execute("SELECT file_path FROM videos WHERE id = ?", (video_id,)).fetchone()
    if video is None:
        raise HTTPException(404, "Vídeo não encontrado")

    file_path = Path(video["file_path"])
    if not file_path.exists():
        raise HTTPException(404, "Arquivo de vídeo não encontrado no disco")

    return _stream_file(file_path, request)


@app.get("/api/videos/{video_id}/dub-audio")
def dub_audio(video_id: int, request: Request):
    with db.get_conn() as conn:
        video = conn.execute("SELECT dub_status FROM videos WHERE id = ?", (video_id,)).fetchone()
    if video is None:
        raise HTTPException(404, "Vídeo não encontrado")
    if video["dub_status"] != "pronto":
        raise HTTPException(400, "Dublagem ainda não está pronta.")

    file_path = dub_service.DUB_DIR / f"{video_id}.wav"
    if not file_path.exists():
        raise HTTPException(404, "Arquivo de dublagem não encontrado no disco")

    return _stream_file(file_path, request)


def _stream_file(file_path: Path, request: Request) -> StreamingResponse:
    file_size = file_path.stat().st_size
    content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"

    range_header = request.headers.get("range")
    start, end = 0, file_size - 1

    if range_header:
        match = RANGE_RE.match(range_header)
        if match:
            if match.group(1):
                start = int(match.group(1))
                if match.group(2):
                    end = int(match.group(2))
            elif match.group(2):
                # suffix range, e.g. "bytes=-500" means the last 500 bytes
                suffix_len = int(match.group(2))
                start = max(0, file_size - suffix_len)

    chunk_size = end - start + 1

    def iterfile():
        with open(file_path, "rb") as f:
            f.seek(start)
            remaining = chunk_size
            block = 1024 * 1024
            while remaining > 0:
                data = f.read(min(block, remaining))
                if not data:
                    break
                remaining -= len(data)
                yield data

    headers = {
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Accept-Ranges": "bytes",
        "Content-Length": str(chunk_size),
    }
    status_code = 206 if range_header else 200
    return StreamingResponse(iterfile(), status_code=status_code, headers=headers, media_type=content_type)


@app.exception_handler(HTTPException)
def http_exception_handler(request, exc):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
