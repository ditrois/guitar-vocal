# Guitar Vocal

Turn the vocal melody from a song you are allowed to process into a guitar-rendered MP3. The pipeline runs locally on macOS:

```text
audio -> Demucs vocals -> Basic Pitch MIDI -> cleanup -> FluidSynth guitar -> MP3
```

The expected result is a guide track of the **vocal melody played with a guitar sound**, not a full instrumental guitar arrangement.

## Permission and provider terms

Only process media you own or have permission to download and transform. URL support is deliberately permission-gated and does not bypass DRM, authentication, paywalls, geographic restrictions, or other access controls. Provider terms may prohibit or limit downloads even when media is publicly viewable. When a URL cannot or should not be downloaded, obtain the media through an authorized method and use the local-file input.

## Requirements

- Apple Silicon Mac (V1 target)
- Homebrew
- About 5 GB free for Python packages and ML model caches
- Internet access during setup and first model use

## Setup

```bash
git clone https://github.com/ditrois/guitar-vocal.git
cd guitar-vocal
./scripts/setup-macos.sh
source .venv/bin/activate
guitar-vocal --check
```

The setup script uses uv's managed Python 3.11 runtime, installs FFmpeg and FluidSynth through Homebrew when missing, installs the exact Python/ML versions in `uv.lock`, and downloads a checksum-verified GeneralUser GS SoundFont. The SoundFont is stored in `~/Library/Application Support/guitar-vocal/GeneralUser.sf2`.

Use `uv sync --locked --extra pipeline --extra dev` for the full environment.
Do not install the pipeline with plain `pip install .[pipeline]`: Basic Pitch's
old Linux TensorFlow bound needs the documented, tested uv override in this
project. The supported platforms are Apple Silicon macOS and x86_64 Linux;
Intel macOS is unsupported because it forces obsolete Torch packages. Linux
uses the official PyTorch CPU wheels; CUDA/GPU support is not part of V1.

## Usage

Local audio is the recommended and most dependable path:

```bash
guitar-vocal "/path/to/My Song.mp3"
```

Output:

```text
/path/to/My Song - Guitar Vocal.mp3
```

For a URL that you are authorized to download and process:

```bash
guitar-vocal --confirm-authorized "https://example.com/authorized-media"
```

Useful options:

```bash
# Retain input.wav, vocals.wav, raw/clean MIDI, and rendered WAV
guitar-vocal --debug song.m4a

# Choose a General MIDI guitar program
guitar-vocal --style steel song.wav
guitar-vocal --style jazz song.wav
guitar-vocal --style clean song.wav

# Select an output path or a different compatible SoundFont
guitar-vocal -o guide.mp3 --soundfont /path/to/guitar.sf2 song.wav

# Explicitly replace an existing output (input files are never overwritten)
guitar-vocal --force song.wav
```

Run `guitar-vocal --help` for every option.

## Debug output

With `--debug`, intermediates are kept beside the MP3 in a directory named `<output name>.debug`:

```text
My Song - Guitar Vocal.debug/
├── input.wav
├── vocals.wav
├── melody-raw.mid
├── melody-clean.mid
├── guitar-vocal.wav
└── demucs/...
```

These files help distinguish source-separation errors from transcription or guitar-rendering errors.

## Development and tests

```bash
source .venv/bin/activate
uv lock --check
uv sync --locked --extra dev
pytest -m "not e2e"
python scripts/audit_dependencies.py
uv sync --locked --extra pipeline --extra dev
python tests/generate_permitted_fixture.py
pytest -m e2e -s
```

The end-to-end test uses original synthetic audio generated locally. It executes the real FFmpeg, Demucs, Basic Pitch, MIDI cleanup, FluidSynth, and MP3 export stages. No copyrighted song fixture is committed.

The dependency audit checks **every registry package** in the lock, including
optional/platform-specific ML dependencies, and fails on advisories or scanner
errors. It does not ignore advisories. The model pipeline downloads trusted
upstream models on first use; do not load third-party/untrusted checkpoints.
See [security policy](SECURITY.md) and [third-party notices](THIRD_PARTY_NOTICES.md).

## Known limitations

- Dense harmonies, multiple singers, heavy reverb, screaming, rap, and separator leakage can confuse melody extraction.
- Basic Pitch can miss notes, add artifacts, or choose the wrong octave.
- The cleanup favors stable fretted pitches over copying dense vocal vibrato automation.
- SoundFont synthesis does not recreate human fret choice, picking, slides, hammer-ons, or muting.
- Long tracks can take several minutes and use significant memory.
- Demucs and Basic Pitch model/framework compatibility is the reason V1 pins Python 3.11.
- URL extraction is best-effort and can change when a provider changes its site.

The detailed product plan, acceptance criteria, and test plan are in [`docs/PRODUCT_PLAN.md`](docs/PRODUCT_PLAN.md) and [GitHub issue #1](https://github.com/ditrois/guitar-vocal/issues/1).
