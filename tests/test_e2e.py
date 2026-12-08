from pathlib import Path
import importlib.util
import shutil
import subprocess

import pretty_midi
import pytest

from guitar_vocal.pipeline import Pipeline, PipelineOptions, default_soundfont
from generate_permitted_fixture import generate


@pytest.mark.e2e
@pytest.mark.parametrize("backend", ["native", "tflite"])
def test_real_pipeline_produces_audible_mp3(tmp_path: Path, backend, monkeypatch) -> None:
    required = ["ffmpeg", "ffprobe", "fluidsynth"]
    if any(shutil.which(command) is None for command in required) or not default_soundfont().is_file():
        pytest.skip("production audio dependencies are not installed")

    if backend == "tflite":
        if importlib.util.find_spec("tensorflow") is None:
            pytest.skip("TensorFlow is required to verify the Linux TFLite backend")
        monkeypatch.setattr("guitar_vocal.pipeline.pitch_model_suffix", lambda: "tflite")

    fixture = tmp_path / "Original Test Melody.wav"
    output = tmp_path / "result.mp3"
    generate(fixture)

    result = Pipeline(
        PipelineOptions(input_value=str(fixture), output=output, debug=True, style="nylon"),
        progress=lambda _: None,
    ).run()

    assert result.output == output
    assert output.stat().st_size > 1_000
    assert result.debug_directory is not None
    clean_midi = result.debug_directory / "melody-clean.mid"
    assert clean_midi.exists()
    notes = pretty_midi.PrettyMIDI(str(clean_midi)).instruments[0].notes
    assert notes
    assert all(40 <= note.pitch <= 88 for note in notes)
    assert [note.pitch for note in notes[:6]] == [60, 64, 67, 64, 69, 67]

    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(output),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert float(probe.stdout.strip()) > 1.0

    silence = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(output),
            "-af",
            "volumedetect",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    assert "mean_volume: -91.0 dB" not in silence.stderr
