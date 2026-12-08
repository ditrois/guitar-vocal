# Security

This is a local CLI, not a hosted upload service. Only process media you own or
are permitted to transform. Do not expose the CLI as an unauthenticated service
or run it with administrative privileges.

## Supported environment

Use the checked-in `uv.lock` with `uv sync --locked --extra pipeline --extra dev`
on Python 3.11, Apple Silicon macOS or x86_64 Linux. Plain pip installation of
the pipeline does not apply our dependency overrides and is unsupported.
The Linux TensorFlow override replaces Basic Pitch 0.4's obsolete upper bound;
the resampy override removes its dependency on deleted `pkg_resources` APIs
without downgrading setuptools to a vulnerable version.
macOS explicitly uses its CoreML backend, and Linux uses the inference-only
TFLite artifact through patched TensorFlow (not legacy SavedModel restoration).
Run the real synthetic pipeline test after any
audio/model dependency change. Never downgrade to an affected ML runtime just
to make a model load.

Only use trusted upstream model artifacts. A model can be executable input;
the CLI does not sandbox model inference. Keep downloaded models, package caches
and debug audio private, and never commit credentials or real private audio.

## Reporting

Do not include secrets, private recordings or exploit payloads in public issues.
Use GitHub's private vulnerability reporting when available. If it is unavailable,
contact the repository owner privately through their GitHub profile before
sharing sensitive details. Ordinary non-sensitive bugs can use this repository's
Issues tab; code changes use its Pull requests tab.

CI tests need read-only repository access. Public/fork PRs must never run on
organization self-hosted runners. Workflow actions are pinned to immutable
commits; dependency audits must not suppress advisories to achieve a green run.

## Public-release disclosure

Commit authorship and historical issue/PR/Actions metadata become public with
repository visibility. Existing history is intentionally preserved with the
owner's consent; new maintenance commits use the GitHub noreply identity.
No separate issue repository is required or used.
