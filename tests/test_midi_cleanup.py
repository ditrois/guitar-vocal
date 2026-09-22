from pathlib import Path

import pretty_midi

from guitar_vocal.midi_cleanup import GUITAR_PROGRAMS, clean_midi


def _write_midi(
    path: Path,
    notes: list[pretty_midi.Note],
    pitch_bends: list[pretty_midi.PitchBend] | None = None,
) -> None:
    midi = pretty_midi.PrettyMIDI()
    instrument = pretty_midi.Instrument(program=0)
    instrument.notes = notes
    instrument.pitch_bends = pitch_bends or []
    midi.instruments.append(instrument)
    midi.write(str(path))


def test_cleanup_filters_folds_merges_and_sets_program(tmp_path: Path) -> None:
    source = tmp_path / "raw.mid"
    destination = tmp_path / "clean.mid"
    _write_midi(
        source,
        [
            pretty_midi.Note(velocity=100, pitch=28, start=0.0, end=0.4),
            pretty_midi.Note(velocity=90, pitch=40, start=0.43, end=0.8),
            pretty_midi.Note(velocity=10, pitch=60, start=1.0, end=1.4),
            pretty_midi.Note(velocity=100, pitch=64, start=1.5, end=1.53),
            pretty_midi.Note(velocity=80, pitch=96, start=2.0, end=2.5),
        ],
    )

    stats = clean_midi(source, destination, style="steel")
    output = pretty_midi.PrettyMIDI(str(destination))
    notes = output.instruments[0].notes

    assert stats.input_notes == 5
    assert stats.output_notes == 2
    assert stats.removed_short == 1
    assert stats.removed_quiet == 1
    assert output.instruments[0].program == GUITAR_PROGRAMS["steel"]
    assert [note.pitch for note in notes] == [40, 84]
    assert notes[0].end > 0.79


def test_cleanup_resolves_simultaneous_and_overlapping_notes(tmp_path: Path) -> None:
    source = tmp_path / "raw.mid"
    destination = tmp_path / "clean.mid"
    _write_midi(
        source,
        [
            pretty_midi.Note(velocity=60, pitch=60, start=0.0, end=0.8),
            pretty_midi.Note(velocity=100, pitch=67, start=0.01, end=0.5),
            pretty_midi.Note(velocity=90, pitch=69, start=0.4, end=0.9),
        ],
    )

    clean_midi(source, destination)
    notes = pretty_midi.PrettyMIDI(str(destination)).instruments[0].notes

    assert [note.pitch for note in notes] == [67, 69]
    assert notes[0].end <= notes[1].start + 0.002


def test_cleanup_stabilizes_octaves_and_discards_vocal_bends(tmp_path: Path) -> None:
    source = tmp_path / "raw.mid"
    destination = tmp_path / "clean.mid"
    _write_midi(
        source,
        [
            pretty_midi.Note(velocity=90, pitch=60, start=0.0, end=0.4),
            pretty_midi.Note(velocity=90, pitch=84, start=0.45, end=0.9),
        ],
        [pretty_midi.PitchBend(pitch=1400, time=0.2)],
    )

    clean_midi(source, destination)
    instrument = pretty_midi.PrettyMIDI(str(destination)).instruments[0]

    assert [note.pitch for note in instrument.notes] == [60, 60]
    assert instrument.pitch_bends == []


def test_cleanup_collapses_short_vibrato_wiggle(tmp_path: Path) -> None:
    source = tmp_path / "raw.mid"
    destination = tmp_path / "clean.mid"
    _write_midi(
        source,
        [
            pretty_midi.Note(velocity=90, pitch=60, start=0.0, end=0.3),
            pretty_midi.Note(velocity=85, pitch=61, start=0.3, end=0.42),
            pretty_midi.Note(velocity=92, pitch=60, start=0.42, end=0.8),
        ],
    )

    clean_midi(source, destination)
    notes = pretty_midi.PrettyMIDI(str(destination)).instruments[0].notes

    assert len(notes) == 1
    assert notes[0].pitch == 60
    assert notes[0].end >= 0.79
