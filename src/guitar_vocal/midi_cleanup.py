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


def _stabilize_octaves(
    notes: list[pretty_midi.Note], *, low_pitch: int, high_pitch: int
) -> list[pretty_midi.Note]:
    """Correct likely octave errors while preserving plausible melodic leaps."""
    if not notes:
        return notes

    previous_pitch = notes[0].pitch
    for note in notes[1:]:
        original_jump = abs(note.pitch - previous_pitch)
        candidates = [
            pitch
            for pitch in range(note.pitch - 36, note.pitch + 37, 12)
            if low_pitch <= pitch <= high_pitch
        ]
        closest = min(candidates, key=lambda pitch: abs(pitch - previous_pitch))
        if original_jump >= 10 and abs(closest - previous_pitch) <= 7:
            note.pitch = closest
        previous_pitch = note.pitch
    return notes


def _smooth_short_wiggles(
    notes: list[pretty_midi.Note], *, max_wiggle_s: float = 0.16
) -> list[pretty_midi.Note]:
    """Collapse brief A-B-A semitone artifacts caused by vocal vibrato."""
    if len(notes) < 3:
        return notes

    result: list[pretty_midi.Note] = []
    index = 0
    while index < len(notes):
        if 0 < index < len(notes) - 1:
            previous = result[-1]
            current = notes[index]
            following = notes[index + 1]
            if (
                previous.pitch == following.pitch
                and abs(current.pitch - previous.pitch) <= 2
                and current.end - current.start <= max_wiggle_s
                and current.start - previous.end <= 0.04
                and following.start - current.end <= 0.04
            ):
                previous.end = following.end
                previous.velocity = max(previous.velocity, current.velocity, following.velocity)
                index += 2
                continue
        result.append(notes[index])
        index += 1
    return result


def clean_midi(
    source: Path,
    destination: Path,
    *,
    style: str = "nylon",
    min_note_ms: int = 100,
    min_velocity: int = 22,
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
    min_duration_s = min_note_ms / 1000.0

    for instrument in midi.instruments:
        if instrument.is_drum:
            continue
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
    cleaned_notes = _stabilize_octaves(
        cleaned_notes,
        low_pitch=low_pitch,
        high_pitch=high_pitch,
    )
    cleaned_notes = _smooth_short_wiggles(cleaned_notes)
    if not cleaned_notes:
        raise ValueError("No usable melody notes remained after MIDI cleanup")

    output = pretty_midi.PrettyMIDI(initial_tempo=midi.estimate_tempo() if input_notes > 1 else 120.0)
    guitar = pretty_midi.Instrument(
        program=GUITAR_PROGRAMS[style],
        is_drum=False,
        name=f"Guitar Vocal ({style})",
    )
    guitar.notes = cleaned_notes
    # Raw vocal pitch bends contain thousands of vibrato samples and make a
    # plucked-guitar SoundFont warble unnaturally. V1 intentionally renders
    # stable fretted pitches instead of copying that automation.
    guitar.pitch_bends = []
    output.instruments.append(guitar)
    destination.parent.mkdir(parents=True, exist_ok=True)
    output.write(str(destination))

    return CleanupStats(
        input_notes=input_notes,
        output_notes=len(cleaned_notes),
        removed_short=removed_short,
        removed_quiet=removed_quiet,
    )
