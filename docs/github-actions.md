# GitHub Actions

Every CI job runs on the standard GitHub-hosted `ubuntu-latest` VM. There is
no OVH/self-hosted routing for pushes, forks or same-repository pull requests.
Tests use Python 3.11; the existing scope detection and final CI gate remain.

Standard hosted runner usage is free for a public repository. While this repo
remains private, usage counts against the organization's included minutes and
may stop at its billing limit. No larger paid runners are selected.

Run `node --test .github/scripts/*.test.mjs` after workflow changes. CI performs
tests/builds only; moving runners does not deploy anything or make the repo public.
