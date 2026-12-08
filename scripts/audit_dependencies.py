"""Audit all registry packages in the universal lock; no ignored advisories."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path


def locked_requirements(lock: dict) -> str:
    packages = sorted({
        # CPU wheel local versions share the upstream release's advisories.
        (package["name"], package["version"].split("+", 1)[0])
        for package in lock["package"]
        if "registry" in package.get("source", {})
    })
    if not packages:
        raise ValueError("No registry packages found; refusing an empty audit")
    return "".join(f"{name}=={version}\n" for name, version in packages)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    lock = tomllib.loads((root / "uv.lock").read_text())
    with tempfile.TemporaryDirectory(prefix="guitar-vocal-audit-") as directory:
        requirements = Path(directory) / "requirements.txt"
        requirements.write_text(locked_requirements(lock))
        result = subprocess.run([
            sys.executable, "-m", "pip_audit", "--no-deps", "--disable-pip",
            "--progress-spinner", "off", "--format", "json",
            "--requirement", str(requirements),
        ], check=False, capture_output=True, text=True)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    if result.stdout:
        print(result.stdout)
    if result.returncode:
        return result.returncode
    scanned = json.loads(result.stdout)["dependencies"]
    if len(scanned) != len(locked_requirements(lock).splitlines()) or any(
        dependency.get("skip_reason") or dependency.get("vulns") for dependency in scanned
    ):
        print("Incomplete or vulnerable dependency audit; refusing success", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
