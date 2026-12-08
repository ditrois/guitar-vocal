from pathlib import Path

import pytest

from guitar_vocal.errors import GuitarVocalError
from guitar_vocal.pipeline import Pipeline, PipelineOptions, is_url, safe_song_name, pitch_model_suffix


@pytest.mark.parametrize("platform,expected", [("darwin", "coreml"), ("linux", "tflite")])
def test_explicit_inference_model_selection(platform, expected, monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr("guitar_vocal.pipeline.sys", SimpleNamespace(platform=platform))
    assert pitch_model_suffix() == expected


def test_url_detection() -> None:
    assert is_url("https://example.com/song")
    assert not is_url("song.mp3")
    assert not is_url("ftp://example.com/song")


def test_safe_song_name() -> None:
    assert safe_song_name('  My / Song: "Live"  ') == "My - Song- -Live"
    assert safe_song_name("...") == "Untitled"


def test_url_requires_explicit_authorization() -> None:
    pipeline = Pipeline(PipelineOptions(input_value="https://example.com/song"))
    with pytest.raises(GuitarVocalError, match="--confirm-authorized"):
        pipeline.run()


def test_missing_local_file_fails_before_dependency_checks(tmp_path: Path) -> None:
    pipeline = Pipeline(PipelineOptions(input_value=str(tmp_path / "missing.wav")))
    with pytest.raises(GuitarVocalError, match="does not exist"):
        pipeline.run()


def test_output_cannot_replace_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "song.wav"
    source.write_bytes(b"audio")
    pipeline = Pipeline(PipelineOptions(input_value=str(source), output=source))
    monkeypatch.setattr(pipeline, "_check_dependencies", lambda _: None)
    monkeypatch.setattr("guitar_vocal.pipeline.default_soundfont", lambda: source)
    with pytest.raises(GuitarVocalError, match="must not replace"):
        pipeline.run()
