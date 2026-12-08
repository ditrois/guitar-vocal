# Third-party notices

The root MIT license covers Guitar Vocal's own source, not every program,
dependency, model or SoundFont that the setup process downloads.

| Component | Upstream terms |
| --- | --- |
| Demucs | [MIT source license](https://github.com/adefossez/demucs/blob/main/LICENSE); separately consult the upstream model notices |
| Spotify Basic Pitch | [Apache-2.0](https://github.com/spotify/basic-pitch/blob/v0.4.0/LICENSE) |
| PrettyMIDI | [MIT](https://github.com/craffel/pretty-midi/blob/main/LICENSE.txt) |
| PyTorch | [BSD-style license and third-party notices](https://github.com/pytorch/pytorch/blob/main/LICENSE) |
| TensorFlow | [Apache-2.0](https://github.com/tensorflow/tensorflow/blob/master/LICENSE) |
| FFmpeg | [LGPL/GPL depending on the installed build](https://ffmpeg.org/legal.html) |
| FluidSynth | [LGPL-2.1-or-later](https://github.com/FluidSynth/fluidsynth/blob/master/LICENSE) |
| GeneralUser GS | [Separate SoundFont License v2.0](https://github.com/ad-si/GeneralUser/blob/b9fdc98c358eeb6fb0b01f23de5eff87bfbb280b/LICENSE.txt) |

GeneralUser GS is downloaded at a pinned revision with a verified SHA-256;
it is not committed to this repository. Its license permits private/commercial
music creation but explicitly notes uncertainty about the provenance of some
historical samples. Review those terms for your intended use; this project
does not promise ownership or relicense those samples as MIT.

Transitive dependencies retain their own licenses and notices. If you distribute
a bundled application, models, executable builds or the SoundFont, preserve the
corresponding notices and review that distribution separately. A repository
source license does not grant rights to copyrighted input songs or recordings.
