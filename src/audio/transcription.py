from pathlib import Path
from openai import (
    OpenAI,
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
    APIStatusError,
)
from config.constants import (
    WHISPER_MODEL,
    SUPPORTED_AUDIO_EXTENSIONS,
    MAX_AUDIO_FILE_SIZE_MB,
)


def validate_audio_file(path: str) -> Path:
    file_path = Path(path)

    if not file_path.is_file():
        raise ValueError(f"File not found: '{path}'")

    if file_path.suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
        raise ValueError(
            f"Unsupported audio format '{file_path.suffix}'. "
            f"Expected one of {SUPPORTED_AUDIO_EXTENSIONS}."
        )

    size_mb = file_path.stat().st_size / (1024 * 1024)
    if size_mb > MAX_AUDIO_FILE_SIZE_MB:
        raise ValueError(
            f"File is {size_mb:.1f}MB, which exceeds the "
            f"{MAX_AUDIO_FILE_SIZE_MB}MB Whisper API limit. "
            "Consider splitting the file into smaller segments."
        )

    return file_path


def transcribe_audio(path: str, client: OpenAI) -> str:
    file_path = validate_audio_file(path)

    try:
        with open(file_path, "rb") as audio_file:
            response = client.audio.transcriptions.create(
                model=WHISPER_MODEL,
                file=audio_file,
            )
    except (RateLimitError, APITimeoutError, APIConnectionError, APIStatusError) as e:
        raise RuntimeError(f"Failed to transcribe '{path}': {e}") from e

    return response.text


def transcribe_audio_with_segments(path: str, client: OpenAI) -> list[dict]:
    file_path = validate_audio_file(path)

    try:
        with open(file_path, "rb") as audio_file:
            response = client.audio.transcriptions.create(
                model=WHISPER_MODEL,
                file=audio_file,
                response_format="verbose_json",
            )
    except (RateLimitError, APITimeoutError, APIConnectionError, APIStatusError) as e:
        raise RuntimeError(f"Failed to transcribe '{path}': {e}") from e

    return [
        {"start": seg.start, "end": seg.end, "text": seg.text.strip()}
        for seg in response.segments
    ]


def format_segments(segments: list[dict]) -> str:
    lines = []
    for seg in segments:
        minutes, seconds = divmod(int(seg["start"]), 60)
        lines.append(f"[{minutes:02d}:{seconds:02d}] {seg['text']}")
    return "\n".join(lines)