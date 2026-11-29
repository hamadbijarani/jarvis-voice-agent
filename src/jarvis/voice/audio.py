"""Microphone capture and speaker playback with guarded optional dependencies."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .vad import EnergyVAD, VADConfig


class AudioIO:
    def __init__(self, vad_config: dict | None = None, sample_rate: int = 16000):
        self.config = VADConfig.from_dict(vad_config or {})
        self.config.sample_rate = sample_rate
        self.sample_rate = sample_rate

    def capture(self, vad: EnergyVAD | None = None, max_seconds: float = 30.0) -> bytes:
        """Record mono 16-bit PCM until the user stops speaking."""
        try:
            import sounddevice as sd  # type: ignore
        except (ImportError, OSError) as exc:  # pragma: no cover - optional system lib
            raise RuntimeError(
                "Microphone input needs the [voice] extra and PortAudio "
                "(apt install libportaudio2 / brew install portaudio)"
            ) from exc

        detector = vad or EnergyVAD(self.config)
        detector.reset()
        chunks: list[bytes] = []
        started = False
        block = int(self.sample_rate * 0.02)
        deadline = time.monotonic() + max_seconds
        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            blocksize=block,
        ) as stream:
            while time.monotonic() < deadline:
                data, _ = stream.read(block)
                raw = data.tobytes()
                changed = detector.feed(raw)
                if changed and detector.speaking:
                    started = True
                if started:
                    chunks.append(raw)
                if started and changed and not detector.speaking:
                    break
        return b"".join(chunks)

    @staticmethod
    def play(data: bytes) -> None:
        """Play MP3 bytes using whatever local player exists."""
        tmp = Path(tempfile.mkstemp(suffix=".mp3")[1])
        try:
            tmp.write_bytes(data)
            player, args = AudioIO._player()
            if player is None:
                raise RuntimeError("No audio player found (install ffplay)")
            subprocess.run([player, *args, str(tmp)], check=False, timeout=120)
        finally:
            tmp.unlink(missing_ok=True)

    @staticmethod
    def _player() -> tuple[str | None, list[str]]:
        ffplay = shutil.which("ffplay")
        if ffplay:
            return ffplay, ["-nodisp", "-autoexit", "-loglevel", "quiet"]
        if shutil.which("afplay"):
            return "afplay", []
        if shutil.which("paplay"):
            return "paplay", []
        if shutil.which("aplay"):
            return "aplay", []
        if shutil.which("powershell"):
            return "powershell", [
                "-NoProfile",
                "-Command",
                "(New-Object Media.SoundPlayer $args[0]).PlaySync()",
                "--",
            ]
        return None, []
