import mimetypes
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import db, dub_service, pipeline
from .scanner import find_videos, title_from_filename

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


# ---------- courses ----------

@app.post("/api/import")
def import_path(body: ImportRequest):
    path = Path(body.path)
    if not path.exists():
        raise HTTPException(400, f"Caminho não encontrado: {body.path}")

    with db.get_conn() as conn:
        if path.is_dir():
            videos = find_videos(path)
            if not videos:
                raise HTTPException(400, "Nenhum vídeo encontrado nessa pasta.")
            cur = conn.execute(
                "INSERT INTO courses (name, folder_path, created_at) VALUES (?, ?, ?)",
                (path.name, str(path), db.now()),
            )
            course_id = cur.lastrowid
            for i, v in enumerate(videos):
                conn.execute(
                    "INSERT INTO videos (course_id, file_path, title, order_index) VALUES (?, ?, ?, ?)",
                    (course_id, str(v), title_from_filename(v), i),
                )
        else:
            cur = conn.execute(
                "INSERT INTO courses (name, folder_path, created_at) VALUES (?, ?, ?)",
                (title_from_filename(path), str(path.parent), db.now()),
            )
            course_id = cur.lastrowid
            conn.execute(
                "INSERT INTO videos (course_id, file_path, title, order_index) VALUES (?, ?, ?, 0)",
                (course_id, str(path), title_from_filename(path)),
            )

    with db.get_conn() as conn:
        video_ids = [row["id"] for row in conn.execute(
            "SELECT id FROM videos WHERE course_id = ?", (course_id,)
        )]
    for video_id in video_ids:
        pipeline.enqueue(video_id)

    return {"course_id": course_id}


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
def delete_course(course_id: int):
    with db.get_conn() as conn:
        cur = conn.execute("DELETE FROM courses WHERE id = ?", (course_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Curso não encontrado")
    return {"ok": True}


@app.delete("/api/videos/{video_id}")
def delete_video(video_id: int):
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
