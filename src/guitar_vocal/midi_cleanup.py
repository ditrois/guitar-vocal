"""Turn noisy polyphonic transcription MIDI into a practical melody track."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pretty_midi


GUITAR_PROGRAMS = {
    "nylon": 24,
    "steel": 25,
    "jazz": 26,
    "clean": 27,
}


@dataclass(frozen=True)
class CleanupStats:
    input_notes: int
    output_notes: int
    removed_short: int
    removed_quiet: int


def _fold_into_range(pitch: int, low: int, high: int) -> int:
    while pitch < low:
        pitch += 12
    while pitch > high:
        pitch -= 12
    return min(high, max(low, pitch))


def _clone_note(note: pretty_midi.Note, pitch: int) -> pretty_midi.Note:
    velocity = min(112, max(58, int(round(55 + note.velocity * 0.45))))
    return pretty_midi.Note(
        velocity=velocity,
        pitch=pitch,
        start=float(note.start),
        end=float(note.end),
    )


def _make_monophonic(
    notes: list[pretty_midi.Note], *, merge_gap_s: float, min_duration_s: float
) -> list[pretty_midi.Note]:
    """Prefer strong simultaneous notes and trim ordinary vocal transitions."""
    if not notes:
        return []

    notes.sort(key=lambda note: (note.start, -note.velocity, -note.pitch))
    result: list[pretty_midi.Note] = []

    for note in notes:
        if not result:
            result.append(note)
            continue

        previous = result[-1]
        same_onset = abs(note.start - previous.start) <= 0.03
        if same_onset:
            if note.velocity > previous.velocity:
                result[-1] = note
            continue

        if note.pitch == previous.pitch and note.start - previous.end <= merge_gap_s:
            previous.end = max(previous.end, note.end)
            previous.velocity = max(previous.velocity, note.velocity)
            continue

        if note.start < previous.end:
            previous.end = note.start
            if previous.end - previous.start < min_duration_s:
                result.pop()
        result.append(note)

    return [note for note in result if note.end - note.start >= min_duration_s]


def clean_midi(
    source: Path,
    destination: Path,
    *,
    style: str = "nylon",
    min_note_ms: int = 70,
    min_velocity: int = 18,
    low_pitch: int = 40,
    high_pitch: int = 88,
    merge_gap_ms: int = 80,
) -> CleanupStats:
    """Clean Basic Pitch output and write one General MIDI guitar track."""
    if style not in GUITAR_PROGRAMS:
        raise ValueError(f"Unknown guitar style: {style}")

    midi = pretty_midi.PrettyMIDI(str(source))
    input_notes = sum(len(instrument.notes) for instrument in midi.instruments if not instrument.is_drum)
    removed_short = 0
    removed_quiet = 0
    candidates: list[pretty_midi.Note] = []
    pitch_bends: list[pretty_midi.PitchBend] = []
    min_duration_s = min_note_ms / 1000.0

    for instrument in midi.instruments:
        if instrument.is_drum:
            continue
        pitch_bends.extend(instrument.pitch_bends)
        for note in instrument.notes:
            if note.end - note.start < min_duration_s:
                removed_short += 1
                continue
            if note.velocity < min_velocity:
                removed_quiet += 1
                continue
            candidates.append(_clone_note(note, _fold_into_range(note.pitch, low_pitch, high_pitch)))

    cleaned_notes = _make_monophonic(
        candidates,
        merge_gap_s=merge_gap_ms / 1000.0,
        min_duration_s=min_duration_s,
    )
    if not cleaned_notes:
        raise ValueError("No usable melody notes remained after MIDI cleanup")

    output = pretty_midi.PrettyMIDI(initial_tempo=midi.estimate_tempo() if input_notes > 1 else 120.0)
    guitar = pretty_midi.Instrument(
        program=GUITAR_PROGRAMS[style],
        is_drum=False,
        name=f"Guitar Vocal ({style})",
    )
    guitar.notes = cleaned_notes
    if pitch_bends:
        last_end = cleaned_notes[-1].end
        guitar.pitch_bends = [bend for bend in pitch_bends if bend.time <= last_end]
    output.instruments.append(guitar)
    destination.parent.mkdir(parents=True, exist_ok=True)
    output.write(str(destination))

    return CleanupStats(
        input_notes=input_notes,
        output_notes=len(cleaned_notes),
        removed_short=removed_short,
        removed_quiet=removed_quiet,
    )
