# Build an authorized audio-to-guitar-vocal CLI

## Product goal

Create a macOS/Apple Silicon-first command-line tool that takes either a local audio file or an authorized downloadable media URL and produces one MP3 containing the song's isolated vocal melody rendered with a guitar sound. The primary interaction should be one command:

```bash
guitar-vocal INPUT
```

The default output is:

```text
<song> - Guitar Vocal.mp3
```

This first version optimizes for a dependable, inspectable local workflow rather than real-time processing or perfect transcription. It should automate the mechanical pipeline while making limitations audible and debuggable.

## Legal and permission boundary

- Local files are the primary, guaranteed input path.
- URL acquisition is allowed only when the user explicitly confirms that they own the media or have permission to download and process it.
- The CLI must not bypass authentication, DRM, paywalls, geographic restrictions, or other access controls.
- URL support is best-effort because provider terms and download mechanisms change. A URL failure must direct the user to the local-file fallback.
- The user remains responsible for copyright, provider terms, and any publication or redistribution of source or output audio.

## Architecture and free/local stack

The orchestration layer is a Python 3.11 CLI. Heavy audio work stays in mature local tools:

| Stage | Tool | Purpose |
| --- | --- | --- |
| Input normalization | FFmpeg | Decode arbitrary supported local audio to a stable WAV format |
| Authorized URL acquisition | yt-dlp, optional | Download only media the user is authorized to obtain |
| Vocal isolation | Demucs `htdemucs`, two-stem mode | Separate vocals from accompaniment |
| Melody extraction | Spotify Basic Pitch | Transcribe isolated vocals to MIDI |
| MIDI cleanup | `pretty_midi` | Make the transcription monophonic and guitar-playable |
| Guitar synthesis | FluidSynth | Render cleaned MIDI through a SoundFont |
| Guitar bank | GeneralUser GS | Freely usable GM/GS SoundFont with acoustic and electric guitar programs |
| Final encoding | FFmpeg/LAME | Normalize and export an MP3 |

Demucs is invoked behind a small backend boundary because its original upstream repository is archived. This keeps replacement by a maintained source-separation backend practical without changing the CLI contract.

## Processing pipeline

```text
local audio or authorized URL
  -> input.wav (44.1 kHz stereo PCM)
  -> Demucs two-stem separation
  -> vocals.wav
  -> Basic Pitch transcription
  -> raw MIDI
  -> MIDI cleanup
  -> guitar MIDI
  -> FluidSynth guitar WAV
  -> FFmpeg loudness/peak-safe MP3 encode
  -> <song> - Guitar Vocal.mp3
```

Temporary files are created in an isolated working directory. They are removed after a successful normal run and retained under a stable output-adjacent debug directory when `--debug` is set.

## CLI user experience

```bash
guitar-vocal INPUT [OPTIONS]
```

Required behavior:

- `INPUT` accepts a local audio path or `http(s)` URL.
- `-o, --output PATH` overrides the default output location.
- `--style nylon|steel|jazz|clean` selects a practical General MIDI guitar program.
- `--soundfont PATH` overrides the configured SoundFont.
- `--confirm-authorized` is mandatory for all URL inputs.
- `--debug` retains normalized audio, isolated vocals, raw MIDI, cleaned MIDI, and rendered WAV.
- `--force` explicitly permits replacement of an existing output; the input file itself is never overwritten.
- `--separator-model` permits an explicit Demucs model override.
- Clear progress messages identify the current stage.
- Failures name the missing command/model/file and give a concrete remediation command.

## Automatic MIDI cleanup

Basic Pitch can interpret breaths, vocal vibrato, consonants, harmonics, and separator leakage as notes. The cleanup stage will:

1. discard notes shorter than a configurable minimum duration;
2. discard very low-velocity/confidence-like events;
3. fold octave errors into the configured guitar range where possible;
4. merge near-adjacent repeated notes;
5. resolve overlaps into a single melody line, preferring stronger simultaneous events;
6. trim transitions so adjacent melody notes do not overlap;
7. discard dense raw vocal pitch-bend automation that makes fretted guitar samples warble unnaturally;
8. set the General MIDI instrument program for the requested guitar style; and
9. scale velocities into a useful, non-flat guitar response.

V1 deliberately avoids aggressive beat quantization because expressive vocal timing is usually preferable to rhythmically incorrect snapping when BPM/downbeat estimation is uncertain.

## Guitar rendering

FluidSynth renders the cleaned MIDI through GeneralUser GS. Styles map to General MIDI programs:

- `nylon`: acoustic guitar (nylon), program 24 (zero-based 24)
- `steel`: acoustic guitar (steel), program 25
- `jazz`: electric guitar (jazz), program 26
- `clean`: electric guitar (clean), program 27

The setup script downloads a pinned GeneralUser GS SoundFont artifact and verifies its SHA-256 digest. Users may supply any compatible `.sf2` or `.sf3` file with `--soundfont`.

## Dependencies and setup

Target: macOS on Apple Silicon.

System dependencies:

- Homebrew
- Python 3.11 (uv-managed to avoid macOS/Homebrew post-install incompatibilities)
- FFmpeg
- FluidSynth

Python environment:

- Demucs
- Spotify Basic Pitch
- PrettyMIDI and MIDI/audio transitive dependencies
- Click for the CLI

The setup command should create a project-local virtual environment, install pinned Python dependencies, install/check system packages, fetch the pinned SoundFont, and print the runnable command. Model weights may download on first use and should remain in the normal framework cache.

## Milestones

### M1: Repository and executable skeleton

- Package metadata, CLI entry point, license, README, and dependency diagnostics.
- Local/URL input validation and permission gate.

### M2: Working audio pipeline

- FFmpeg normalization.
- Demucs two-stem vocal isolation.
- Basic Pitch MIDI extraction.
- Deterministic MIDI cleanup.
- FluidSynth rendering and MP3 export.

### M3: Reproducible macOS setup

- Apple Silicon bootstrap script.
- Pinned and checksummed SoundFont.
- Actionable failure messages.

### M4: Verification and hardening

- Unit tests for naming, permission checks, cleanup, and command failure behavior.
- Integration test with synthetic permitted audio.
- Full end-to-end test using installed production dependencies and actual model inference.
- CI for the fast test suite.

## Acceptance criteria

- A fresh Apple Silicon macOS environment can be set up using the documented commands.
- `guitar-vocal /path/to/song.wav` exits successfully and creates `<song> - Guitar Vocal.mp3`.
- The resulting MP3 is non-empty, decodable by FFmpeg, and contains audible synthesized notes derived from the input vocal melody.
- URL input without `--confirm-authorized` exits before any network acquisition.
- URL input with confirmation uses yt-dlp without attempting to bypass access controls and offers the local-file fallback on failure.
- `--debug` retains every named intermediate artifact.
- All fast automated tests pass.
- The real end-to-end fixture test runs through FFmpeg, Demucs, Basic Pitch, MIDI cleanup, FluidSynth, and MP3 export rather than mocking those stages.
- No copyrighted test song is committed; test audio is generated locally or explicitly licensed for this use.

## Testing plan

### Fast automated tests

- Input classification and URL authorization gate.
- Safe title/output filename generation.
- Style-to-program mapping.
- MIDI cleanup: short-note removal, range folding, repeated-note merging, overlap resolution, and output program.
- Dependency diagnostics and subprocess error translation.

### Component smoke tests

- Generate a short synthetic vocal-like monophonic melody with harmonics and an accompaniment bed.
- Confirm FFmpeg normalization and MP3 encode/decode.
- Confirm FluidSynth can render a known MIDI note using the downloaded SoundFont.
- Confirm Basic Pitch emits at least one note from the synthetic vocal stem.

### Real end-to-end test

Run the normal CLI on the generated fixture with real model inference. Validate:

- expected intermediate files exist under `--debug`;
- cleaned MIDI contains notes inside the playable range;
- output duration and sample stream are valid;
- MP3 has non-silent audio above a conservative RMS threshold; and
- the command exits zero and reports the final path.

### Manual listening check

Listen to the generated test MP3 to confirm the dominant pitch contour follows the synthetic source melody and the timbre is recognizably guitar-like. Document artifacts and limitations rather than claiming note-perfect transcription.

## Expected limitations after V1

- Dense harmony, backing vocals, heavy reverb, screams, rap, and separator leakage reduce transcription quality.
- Basic Pitch may produce octave errors or miss expressive transitions.
- A SoundFont is sample synthesis, so phrasing will not fully match a human guitarist.
- Demucs inference is compute- and memory-intensive and may be slow on long tracks.
- First use may require model downloads.
- URL support can break when providers change and is intentionally secondary to local-file input.
- The tool cannot determine whether the user has legal permission; it can only require explicit confirmation and document the boundary.
