from functools import lru_cache
from io import BytesIO
from os import getenv
from threading import Lock

import av
import numpy as np
from fastapi import APIRouter, HTTPException, Request
from faster_whisper import WhisperModel
from starlette.concurrency import run_in_threadpool

router = APIRouter()
SAMPLE_RATE = 16_000
MAX_AUDIO_SECONDS = 46
MAX_AUDIO_BYTES = 4 * 1024 * 1024
transcription_slot = Lock()


@lru_cache(maxsize=1)
def whisper_model():
    return WhisperModel(
        getenv("WHISPER_MODEL", "base"),
        device="cpu",
        compute_type="int8",
        cpu_threads=2,
    )


def decode_recording(recording: bytearray) -> np.ndarray:
    resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
    samples = []
    sample_count = 0

    def append_frame(frame):
        nonlocal sample_count
        sample_count += frame.samples
        if sample_count > SAMPLE_RATE * MAX_AUDIO_SECONDS:
            raise HTTPException(413, "Recording is too long")
        samples.append(frame.to_ndarray().reshape(-1))

    try:
        with av.open(BytesIO(recording)) as container:
            if not container.streams.audio:
                raise HTTPException(400, "Audio track is missing")
            for frame in container.decode(audio=0):
                for output in resampler.resample(frame):
                    append_frame(output)
            for output in resampler.resample(None):
                append_frame(output)
    except (av.error.FFmpegError, ValueError):
        raise HTTPException(400, "Unsupported or damaged recording") from None

    if not samples:
        raise HTTPException(422, "No speech detected")
    return np.concatenate(samples).astype(np.float32) / 32768


def transcribe_recording(recording: bytearray) -> str:
    samples = decode_recording(recording)
    segments, _ = whisper_model().transcribe(
        samples,
        language="ru",
        beam_size=1,
        vad_filter=True,
        condition_on_previous_text=False,
    )
    text = " ".join(segment.text.strip() for segment in segments).strip()
    if not text:
        raise HTTPException(422, "No speech detected")
    return text


@router.post("/api/transcribe")
async def transcribe(request: Request):
    recording = bytearray()
    async for chunk in request.stream():
        if len(recording) + len(chunk) > MAX_AUDIO_BYTES:
            raise HTTPException(413, "Recording is too large")
        recording.extend(chunk)
    if not recording:
        raise HTTPException(400, "Recording is empty")
    if not transcription_slot.acquire(blocking=False):
        raise HTTPException(429, "Transcription is busy")

    try:
        text = await run_in_threadpool(transcribe_recording, recording)
    finally:
        transcription_slot.release()

    return {"text": text}
