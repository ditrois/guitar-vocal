from pathlib import Path

import pretty_midi

from guitar_vocal.midi_cleanup import GUITAR_PROGRAMS, clean_midi


def _write_midi(path: Path, notes: list[pretty_midi.Note]) -> None:
    midi = pretty_midi.PrettyMIDI()
    instrument = pretty_midi.Instrument(program=0)
    instrument.notes = notes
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
