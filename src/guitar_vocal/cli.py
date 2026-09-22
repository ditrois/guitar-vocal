from __future__ import annotations

from pathlib import Path

import click

from . import __version__
from .errors import GuitarVocalError
from .pipeline import Pipeline, PipelineOptions, SUPPORTED_STYLES, dependency_report


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("input_value", metavar="INPUT", required=False)
@click.option("-o", "--output", type=click.Path(path_type=Path), help="Output MP3 path.")
@click.option("--style", type=click.Choice(SUPPORTED_STYLES), default="nylon", show_default=True)
@click.option("--soundfont", type=click.Path(path_type=Path), help="Compatible .sf2/.sf3 file.")
@click.option("--separator-model", default="htdemucs", show_default=True, help="Demucs model name.")
@click.option("--confirm-authorized", is_flag=True, help="Confirm permission to download/process URL media.")
@click.option("--debug", is_flag=True, help="Keep intermediate WAV and MIDI files.")
@click.option("--force", is_flag=True, help="Replace an existing output MP3.")
@click.option("--check", is_flag=True, help="Check dependencies and exit.")
@click.version_option(__version__)
def main(
    input_value: str | None,
    output: Path | None,
    style: str,
    soundfont: Path | None,
    separator_model: str,
    confirm_authorized: bool,
    debug: bool,
    force: bool,
    check: bool,
) -> None:
    """Render the isolated vocal melody from INPUT as a guitar MP3.

    INPUT may be a local audio file or an authorized downloadable HTTP(S) URL.
    URL use requires --confirm-authorized. The local-file path is the reliable
    fallback when a provider cannot or should not be downloaded from directly.
    """
    if check:
        failures = 0
        for name, available, detail in dependency_report():
            failures += int(not available and name != "yt-dlp")
            click.echo(f"{'✓' if available else '✗'} {name}: {detail}")
        if failures:
            raise click.ClickException("Required dependencies are missing; run scripts/setup-macos.sh")
        return

    if not input_value:
        raise click.UsageError("Missing argument INPUT")

    options = PipelineOptions(
        input_value=input_value,
        output=output,
        style=style,
        soundfont=soundfont,
        debug=debug,
        confirm_authorized=confirm_authorized,
        separator_model=separator_model,
        force=force,
    )
    try:
        result = Pipeline(options, progress=lambda message: click.echo(f"→ {message}")).run()
    except GuitarVocalError as exc:
        raise click.ClickException(str(exc)) from exc

    click.echo(
        f"✓ Created {result.output}\n"
        f"  Melody notes: {result.cleanup.input_notes} detected, "
        f"{result.cleanup.output_notes} retained"
    )
    if result.debug_directory:
        click.echo(f"  Debug files: {result.debug_directory}")


if __name__ == "__main__":
    main()
