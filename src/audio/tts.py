import os
from pathlib import Path
from datetime import datetime
import requests
from rich.console import Console
from config.constants import ELEVENLABS_DEFAULT_VOICE_ID

console = Console()

_TTS_ENDPOINT = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"


class TTSEngine:
    def __init__(self):
        self.api_key = os.getenv("ELEVENLABS_API_KEY")
        self.voice_id = os.getenv("ELEVENLABS_VOICE_ID", ELEVENLABS_DEFAULT_VOICE_ID)
        self.enabled = bool(self.api_key)
        self._warned = False

    def speak(self, text: str, out_dir: str = "logs/audio_out") -> str | None:
        if not self.enabled:
            if not self._warned:
                console.print(
                    "[TTS disabled: ELEVENLABS_API_KEY not set. "
                    "Continuing in text-only mode.]",
                    style="dim",
                )
                self._warned = True
            return None

        try:
            response = requests.post(
                _TTS_ENDPOINT.format(voice_id=self.voice_id),
                headers={
                    "xi-api-key": self.api_key,
                    "Content-Type": "application/json",
                    "Accept": "audio/mpeg",
                },
                json={
                    "text": text,
                    "model_id": "eleven_multilingual_v2",
                    "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
                },
                timeout=30,
            )
            response.raise_for_status()
        except requests.RequestException as e:
            console.print(f"[TTS request failed: {e}]", style="bold orange1")
            return None

        Path(out_dir).mkdir(parents=True, exist_ok=True)
        filename = f"{out_dir}/reply_{datetime.now():%Y%m%d_%H%M%S}.mp3"
        with open(filename, "wb") as f:
            f.write(response.content)
        return filename