"""Generate an original, synthetic vocal-like melody plus quiet accompaniment."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path


SAMPLE_RATE = 44_100
MELODY = [(261.63, 1.0), (329.63, 1.0), (392.00, 1.0), (329.63, 1.0), (440.00, 1.5), (392.00, 1.5)]


def generate(path: Path) -> None:
    samples: list[int] = []
    phase = 0.0
    elapsed = 0.0
    for frequency, duration in MELODY:
        count = int(SAMPLE_RATE * duration)
        for index in range(count):
            local_time = index / SAMPLE_RATE
            attack = min(1.0, local_time / 0.08)
            release = min(1.0, (duration - local_time) / 0.12)
            envelope = max(0.0, min(attack, release))
            vibrato_frequency = frequency * (1.0 + 0.006 * math.sin(2 * math.pi * 5.2 * elapsed))
            phase += 2 * math.pi * vibrato_frequency / SAMPLE_RATE
            vocal = (
                math.sin(phase)
                + 0.10 * math.sin(2 * phase)
                + 0.04 * math.sin(3 * phase)
            ) * envelope
            accompaniment = 0.02 * math.sin(2 * math.pi * 110.0 * elapsed)
            value = int(max(-1.0, min(1.0, 0.70 * vocal + accompaniment)) * 32767)
            samples.append(value)
            elapsed += 1 / SAMPLE_RATE

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(b"".join(struct.pack("<h", sample) for sample in samples))


if __name__ == "__main__":
    generate(Path("tests/fixtures/permitted-synthetic-melody.wav"))
