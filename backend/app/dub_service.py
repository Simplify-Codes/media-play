import threading
import wave
from pathlib import Path
from typing import Callable, Optional

import numpy as np
from piper import PiperVoice
from piper.download_voices import download_voice

VOICE_NAME = "pt_BR-faber-medium"
VOICE_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "piper-voices"
DUB_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "dubs"

_voice = None
_voice_lock = threading.Lock()


def _get_voice() -> PiperVoice:
    global _voice
    if _voice is None:
        with _voice_lock:
            if _voice is None:
                VOICE_DIR.mkdir(parents=True, exist_ok=True)
                model_path = VOICE_DIR / f"{VOICE_NAME}.onnx"
                if not model_path.exists():
                    download_voice(VOICE_NAME, VOICE_DIR)
                _voice = PiperVoice.load(model_path, use_cuda=False)
    return _voice


def _synthesize_segment(voice: PiperVoice, text: str) -> np.ndarray:
    chunks = [chunk.audio_float_array for chunk in voice.synthesize(text)]
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks)


def build_dub_track(
    video_id: int,
    segments: list,
    duration_sec: float,
    on_progress: Optional[Callable[[int, int], None]] = None,
) -> Path:
    """segments: rows with start_sec, end_sec, text_pt, ordered by idx."""
    voice = _get_voice()
    sample_rate = voice.config.sample_rate

    total_samples = max(1, int(round(duration_sec * sample_rate)))
    track = np.zeros(total_samples, dtype=np.float32)

    total = len(segments)
    for done, seg in enumerate(segments, start=1):
        text = (seg["text_pt"] or "").strip()
        if text:
            audio = _synthesize_segment(voice, text)
            if audio.size > 0:
                window_sec = max(0.0, seg["end_sec"] - seg["start_sec"])
                window_samples = int(round(window_sec * sample_rate))
                if window_samples > 0 and audio.size > window_samples * 1.05:
                    # Compress to fit the original speech window (simple linear
                    # resample; changes pitch slightly on very fast lines).
                    src_idx = np.linspace(0, audio.size - 1, window_samples)
                    audio = np.interp(src_idx, np.arange(audio.size), audio).astype(np.float32)

                start_sample = int(round(seg["start_sec"] * sample_rate))
                end_sample = min(total_samples, start_sample + audio.size)
                if start_sample < total_samples and end_sample > start_sample:
                    track[start_sample:end_sample] = audio[: end_sample - start_sample]

        if on_progress:
            on_progress(done, total)

    DUB_DIR.mkdir(parents=True, exist_ok=True)
    out_path = DUB_DIR / f"{video_id}.wav"
    pcm16 = np.clip(track * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_path), "wb") as wav_file:
        wav_file.setframerate(sample_rate)
        wav_file.setsampwidth(2)
        wav_file.setnchannels(1)
        wav_file.writeframes(pcm16.tobytes())

    return out_path
