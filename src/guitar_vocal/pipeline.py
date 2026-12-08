"""Pipeline orchestration with local tools and locally executed ML models."""

from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from platformdirs import user_data_path

from .errors import GuitarVocalError
from .midi_cleanup import CleanupStats, clean_midi


SUPPORTED_STYLES = ("nylon", "steel", "jazz", "clean")


def pitch_model_suffix() -> str:
    # The legacy SavedModel contains optimizer state that modern TensorFlow
    # cannot restore. Use the inference-only models shipped by Basic Pitch.
    return "coreml" if sys.platform == "darwin" else "tflite"


def is_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def safe_song_name(value: str) -> str:
    value = re.sub(r"[\\/:*?\"<>|\x00-\x1f]", "-", value)
    value = re.sub(r"\s+", " ", value).strip(" .-")
    return (value[:160].rstrip() or "Untitled")


def default_soundfont() -> Path:
    override = os.environ.get("GUITAR_VOCAL_SOUNDFONT")
    if override:
        return Path(override).expanduser()
    return user_data_path("guitar-vocal", "ditrois") / "GeneralUser.sf2"


@dataclass(frozen=True)
class PipelineOptions:
    input_value: str
    output: Path | None = None
    style: str = "nylon"
    soundfont: Path | None = None
    debug: bool = False
    confirm_authorized: bool = False
    separator_model: str = "htdemucs"
    force: bool = False


@dataclass(frozen=True)
class PipelineResult:
    output: Path
    debug_directory: Path | None
    cleanup: CleanupStats


class Pipeline:
    def __init__(self, options: PipelineOptions, progress=print):
        self.options = options
        self.progress = progress

    def _say(self, message: str) -> None:
        self.progress(message)

    def _run(self, args: list[str], *, cwd: Path | None = None, capture: bool = False) -> str:
        try:
            completed = subprocess.run(
                args,
                cwd=cwd,
                check=True,
                text=True,
                stdout=subprocess.PIPE if capture else None,
                stderr=subprocess.PIPE if capture else None,
            )
        except FileNotFoundError as exc:
            raise GuitarVocalError(
                f"Required command '{args[0]}' was not found. Run scripts/setup-macos.sh."
            ) from exc
        except subprocess.CalledProcessError as exc:
            detail = (exc.stderr or exc.stdout or "").strip()
            if len(detail) > 1800:
                detail = detail[-1800:]
            suffix = f"\n{detail}" if detail else ""
            raise GuitarVocalError(f"Command failed: {' '.join(args[:4])}{suffix}") from exc
        return completed.stdout.strip() if capture and completed.stdout else ""

    def _check_dependencies(self, url_input: bool) -> None:
        missing = [name for name in ("ffmpeg", "fluidsynth") if shutil.which(name) is None]
        if url_input and shutil.which("yt-dlp") is None:
            missing.append("yt-dlp")
        if importlib.util.find_spec("demucs") is None:
            missing.append("Python package demucs")
        if importlib.util.find_spec("basic_pitch") is None:
            missing.append("Python package basic-pitch")
        if missing:
            raise GuitarVocalError(
                "Missing dependencies: " + ", ".join(missing) + ". Run scripts/setup-macos.sh."
            )

    def _url_title(self, url: str) -> str:
        self._say("Inspecting authorized URL metadata...")
        title = self._run(
            ["yt-dlp", "--no-playlist", "--skip-download", "--print", "%(title)s", url],
            capture=True,
        ).splitlines()
        return safe_song_name(title[-1] if title else "Downloaded song")

    def _acquire_url(self, url: str, work: Path) -> Path:
        self._say("Downloading authorized media...")
        template = str(work / "download.%(ext)s")
        self._run(
            [
                "yt-dlp",
                "--no-playlist",
                "--extract-audio",
                "--audio-format",
                "wav",
                "--audio-quality",
                "0",
                "--output",
                template,
                url,
            ]
        )
        matches = sorted(work.glob("download.*"))
        if not matches:
            raise GuitarVocalError(
                "URL acquisition produced no file. Download authorized media yourself and pass its local path."
            )
        return matches[0]

    def _normalize(self, source: Path, work: Path) -> Path:
        self._say("Normalizing input audio...")
        destination = work / "input.wav"
        self._run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(source),
                "-vn",
                "-ac",
                "2",
                "-ar",
                "44100",
                "-c:a",
                "pcm_s16le",
                str(destination),
            ]
        )
        return destination

    def _separate(self, source: Path, work: Path) -> Path:
        self._say(f"Isolating vocals with Demucs ({self.options.separator_model})...")
        output_root = work / "demucs"
        self._run(
            [
                sys.executable,
                "-m",
                "demucs.separate",
                "--two-stems",
                "vocals",
                "-n",
                self.options.separator_model,
                "--out",
                str(output_root),
                str(source),
            ]
        )
        expected = output_root / self.options.separator_model / source.stem / "vocals.wav"
        if expected.exists():
            return expected
        matches = list(output_root.rglob("vocals.wav"))
        if len(matches) != 1:
            raise GuitarVocalError("Demucs completed but its vocals.wav output could not be located")
        return matches[0]

    def _transcribe(self, vocals: Path, work: Path) -> Path:
        self._say("Extracting vocal melody with Basic Pitch...")
        try:
            from basic_pitch import FilenameSuffix, build_icassp_2022_model_path
            from basic_pitch.inference import predict
        except Exception as exc:  # pragma: no cover - environment-specific import failure
            raise GuitarVocalError(f"Basic Pitch could not start: {exc}") from exc

        try:
            model_path = build_icassp_2022_model_path(FilenameSuffix[pitch_model_suffix()])
            _, midi_data, _ = predict(str(vocals), model_path)
        except Exception as exc:
            raise GuitarVocalError(f"Basic Pitch transcription failed: {exc}") from exc
        raw_midi = work / "melody-raw.mid"
        midi_data.write(str(raw_midi))
        return raw_midi

    def _render(self, midi: Path, soundfont: Path, work: Path) -> Path:
        self._say(f"Rendering {self.options.style} guitar with FluidSynth...")
        rendered = work / "guitar-vocal.wav"
        self._run(
            [
                "fluidsynth",
                "-ni",
                "-g",
                "0.8",
                "-F",
                str(rendered),
                "-r",
                "44100",
                str(soundfont),
                str(midi),
            ]
        )
        return rendered

    def _encode(self, source: Path, destination: Path) -> None:
        self._say("Encoding final MP3...")
        destination.parent.mkdir(parents=True, exist_ok=True)
        self._run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(source),
                "-af",
                (
                    "highpass=f=70,lowpass=f=9500,"
                    "acompressor=threshold=-18dB:ratio=2:attack=15:release=120,"
                    "aecho=0.8:0.35:38|92:0.10|0.05,"
                    "loudnorm=I=-16:TP=-1.5:LRA=11"
                ),
                "-codec:a",
                "libmp3lame",
                "-q:a",
                "2",
                str(destination),
            ]
        )

    def run(self) -> PipelineResult:
        url_input = is_url(self.options.input_value)
        if url_input and not self.options.confirm_authorized:
            raise GuitarVocalError(
                "URL input requires --confirm-authorized. Only process media you own or may download."
            )

        local_source: Path | None = None
        if not url_input:
            local_source = Path(self.options.input_value).expanduser().resolve()
            if not local_source.is_file():
                raise GuitarVocalError(f"Input file does not exist: {local_source}")

        self._check_dependencies(url_input)
        soundfont = (self.options.soundfont or default_soundfont()).expanduser().resolve()
        if not soundfont.is_file():
            raise GuitarVocalError(
                f"SoundFont not found at {soundfont}. Run scripts/setup-macos.sh or pass --soundfont."
            )

        title = self._url_title(self.options.input_value) if url_input else safe_song_name(local_source.stem)
        default_parent = Path.cwd() if url_input else local_source.parent
        destination = (
            self.options.output.expanduser().resolve()
            if self.options.output
            else (default_parent / f"{title} - Guitar Vocal.mp3").resolve()
        )
        if local_source is not None and destination == local_source:
            raise GuitarVocalError("Output path must not replace the input file")
        if destination.exists() and not self.options.force:
            raise GuitarVocalError(f"Output already exists: {destination}. Pass --force to replace it.")

        debug_directory = None
        if self.options.debug:
            debug_base = destination.parent / f"{destination.stem}.debug"
            debug_directory = debug_base
            suffix = 2
            while debug_directory.exists():
                debug_directory = debug_base.with_name(f"{debug_base.name}-{suffix}")
                suffix += 1

        if debug_directory:
            debug_directory.mkdir(parents=True)
            work_context = None
            work = debug_directory
        else:
            work_context = tempfile.TemporaryDirectory(prefix="guitar-vocal-")
            work = Path(work_context.name)

        try:
            source = self._acquire_url(self.options.input_value, work) if url_input else local_source
            normalized = self._normalize(source, work)
            vocals = self._separate(normalized, work)
            stable_vocals = work / "vocals.wav"
            if vocals != stable_vocals:
                shutil.copy2(vocals, stable_vocals)
            raw_midi = self._transcribe(stable_vocals, work)
            clean_path = work / "melody-clean.mid"
            self._say("Cleaning and constraining MIDI melody...")
            try:
                cleanup = clean_midi(raw_midi, clean_path, style=self.options.style)
            except ValueError as exc:
                raise GuitarVocalError(str(exc)) from exc
            rendered = self._render(clean_path, soundfont, work)
            self._encode(rendered, destination)
        finally:
            if work_context is not None:
                work_context.cleanup()

        return PipelineResult(output=destination, debug_directory=debug_directory, cleanup=cleanup)


def dependency_report() -> list[tuple[str, bool, str]]:
    soundfont = default_soundfont()
    return [
        ("Python 3.11", sys.version_info[:2] == (3, 11), sys.version.split()[0]),
        ("FFmpeg", shutil.which("ffmpeg") is not None, shutil.which("ffmpeg") or "missing"),
        ("FluidSynth", shutil.which("fluidsynth") is not None, shutil.which("fluidsynth") or "missing"),
        ("Demucs", importlib.util.find_spec("demucs") is not None, "Python package"),
        ("Basic Pitch", importlib.util.find_spec("basic_pitch") is not None, "Python package"),
        ("yt-dlp", shutil.which("yt-dlp") is not None, shutil.which("yt-dlp") or "optional/missing"),
        ("SoundFont", soundfont.is_file(), str(soundfont)),
    ]
