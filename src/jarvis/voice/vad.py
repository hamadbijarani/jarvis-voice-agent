"""Dependency-free energy voice-activity detection with hysteresis.

Feed 16-bit mono PCM chunks. The detector reports speech start/stop so the
caller can gate the microphone (half-duplex) and implement barge-in.
"""
from __future__ import annotations

import array
import math
from dataclasses import dataclass


@dataclass
class VADConfig:
    energy_threshold: float = 0.012
    start_seconds: float = 0.2
    stop_seconds: float = 1.0
    sample_rate: int = 16000

    @classmethod
    def from_dict(cls, data: dict) -> "VADConfig":
        return cls(
            energy_threshold=float(data.get("energy_threshold", 0.012)),
            start_seconds=float(data.get("start_seconds", 0.2)),
            stop_seconds=float(data.get("stop_seconds", 1.0)),
        )


class EnergyVAD:
    def __init__(self, config: VADConfig | None = None):
        self.config = config or VADConfig()
        self.speaking = False
        self._speech_chunks = 0
        self._silence_chunks = 0

    @staticmethod
    def rms(pcm: bytes) -> float:
        if not pcm:
            return 0.0
        samples = array.array("h")
        samples.frombytes(pcm[: len(pcm) - (len(pcm) % 2)])
        if not samples:
            return 0.0
        return math.sqrt(sum(float(s) * s for s in samples) / len(samples)) / 32768.0

    def feed(self, pcm: bytes) -> bool:
        """Return True when a state change occurs (speech started or stopped)."""
        chunk_seconds = len(pcm) / 2 / self.config.sample_rate or 0.02
        loud = self.rms(pcm) >= self.config.energy_threshold
        changed = False
        if not self.speaking:
            self._speech_chunks = self._speech_chunks + 1 if loud else 0
            if self._speech_chunks * chunk_seconds >= self.config.start_seconds:
                self.speaking, changed = True, True
                self._silence_chunks = 0
        else:
            self._silence_chunks = 0 if loud else self._silence_chunks + 1
            if self._silence_chunks * chunk_seconds >= self.config.stop_seconds:
                self.speaking, changed = False, True
                self._speech_chunks = 0
        return changed

    def reset(self) -> None:
        self.speaking = False
        self._speech_chunks = 0
        self._silence_chunks = 0
