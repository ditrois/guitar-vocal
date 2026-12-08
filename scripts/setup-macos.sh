#!/bin/sh
set -eu

if [ "$(uname -s)" != "Darwin" ]; then
  echo "This setup script currently targets macOS." >&2
  exit 1
fi

if [ "$(uname -m)" != "arm64" ]; then
  echo "This setup supports Apple Silicon only; Intel macOS is not supported." >&2
  exit 1
fi

if ! command -v brew >/dev/null 2>&1; then
  echo "Homebrew is required: https://brew.sh" >&2
  exit 1
fi

if ! command -v uv >/dev/null 2>&1; then
  brew install uv
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  brew install ffmpeg
fi

if ! command -v fluidsynth >/dev/null 2>&1; then
  brew install fluid-synth
fi

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$project_dir"
uv python install 3.11
if [ -x .venv/bin/python ] && .venv/bin/python -c 'import platform, sys; raise SystemExit(sys.version_info[:2] != (3, 11) or not platform.mac_ver()[0])'; then
  echo "Reusing existing Python 3.11 environment at .venv"
else
  uv venv --python 3.11 --managed-python --clear .venv
fi
uv sync --locked --extra pipeline --extra dev

soundfont_dir="$HOME/Library/Application Support/guitar-vocal"
soundfont_path="$soundfont_dir/GeneralUser.sf2"
soundfont_url="https://raw.githubusercontent.com/ad-si/GeneralUser/b9fdc98c358eeb6fb0b01f23de5eff87bfbb280b/GeneralUser.sf2"
soundfont_sha256="f45b6b4a68b6bf3d792fcbb6d7de24dc701a0f89c5900a21ef3aaece993b839a"

mkdir -p "$soundfont_dir"
if [ ! -f "$soundfont_path" ] || [ "$(shasum -a 256 "$soundfont_path" | awk '{print $1}')" != "$soundfont_sha256" ]; then
  temporary_path="$soundfont_path.download"
  curl -L --fail --show-error --output "$temporary_path" "$soundfont_url"
  actual_sha256=$(shasum -a 256 "$temporary_path" | awk '{print $1}')
  if [ "$actual_sha256" != "$soundfont_sha256" ]; then
    rm -f "$temporary_path"
    echo "SoundFont checksum mismatch; refusing to install it." >&2
    exit 1
  fi
  mv "$temporary_path" "$soundfont_path"
fi

echo
echo "Setup complete. Run:"
echo "  source .venv/bin/activate"
echo "  guitar-vocal --check"
echo "  guitar-vocal /path/to/authorized-song.mp3"
