import os
import sys
import threading
from pathlib import Path

from faster_whisper import WhisperModel

_model = None
_model_lock = threading.Lock()

WHISPER_MODEL = os.getenv("MEDIA_PLAY_WHISPER_MODEL", "small")
WHISPER_DEVICE = os.getenv("MEDIA_PLAY_WHISPER_DEVICE", "cuda").lower()
WHISPER_COMPUTE_TYPE = os.getenv(
    "MEDIA_PLAY_WHISPER_COMPUTE_TYPE",
    "float16" if WHISPER_DEVICE == "cuda" else "int8",
)


def _register_cuda_dll_dirs() -> None:
    """ctranslate2 loads cuBLAS/cuDNN on Windows using the classic DLL search
    order (PATH only, not os.add_dll_directory), so the DLL dirs of the
    nvidia-cublas-cu12 / nvidia-cudnn-cu12 pip packages must be prepended to
    PATH explicitly before the model loads."""
    if sys.platform != "win32":
        return
    site_packages = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    bin_dirs = [str(p) for p in site_packages.glob("*/bin")]
    for bin_dir in bin_dirs:
        os.add_dll_directory(bin_dir)
    os.environ["PATH"] = os.pathsep.join(bin_dirs + [os.environ.get("PATH", "")])


def is_loaded() -> bool:
    return _model is not None


def get_model() -> WhisperModel:
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                if WHISPER_DEVICE == "cuda":
                    _register_cuda_dll_dirs()
                cpu_threads = min(8, os.cpu_count() or 4)
                _model = WhisperModel(
                    WHISPER_MODEL,
                    device=WHISPER_DEVICE,
                    compute_type=WHISPER_COMPUTE_TYPE,
                    cpu_threads=cpu_threads,
                )
    return _model


def transcribe(file_path: str):
    """Returns (segment_generator, duration_sec). Each yielded item is (idx, start_sec, end_sec, text_en)."""
    model = get_model()
    segments, info = model.transcribe(file_path, language="en", vad_filter=True)

    def gen():
        for idx, seg in enumerate(segments):
            yield idx, seg.start, seg.end, seg.text.strip()

    return gen(), info.duration
