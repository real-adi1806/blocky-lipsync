# blocky-lipsync

Command-line tool that turns a speech recording into a mouth-shape timeline (JSON) with Rhubarb Lip Sync, then renders a cube-headed face in headless Blender saying it.
It is for speech only; the bundled Claude Code skill is told not to render songs or backing tracks (see Limits).

[![tests](https://github.com/real-adi1806/blocky-lipsync/actions/workflows/tests.yml/badge.svg)](https://github.com/real-adi1806/blocky-lipsync/actions/workflows/tests.yml)
[![licence: MIT + 1 GPL file](https://img.shields.io/badge/licence-MIT%20%2B%201%20GPL%20file-blue)](#licences-and-content)

<p align="center"><img src="docs/demo.gif" width="240" alt="the blocky face saying 8 seconds of a public-domain recording (no sound)">
&nbsp;&nbsp;<img src="docs/shapes.png" width="300" alt="the nine mouth shapes"></p>

The GIF is the face saying 8.3 s of a public-domain recording (credits under Licences and content), made with
`timeline` and `render`; it has no sound. The sheet is `blocky-lipsync sheet --size 720 -o shapes.png`.

## Install

```bash
pip install git+https://github.com/real-adi1806/blocky-lipsync
```

Needs Python 3.10+, `ffmpeg` and Blender on `PATH` (tested with Blender 5.2.3 on macOS; the demo needs macOS `say`).

For word timings (mlx-whisper, Apple Silicon only; pulls in torch, and the first use downloads whisper-medium, 1.5 GB), and for the Reproduce commands below:

```bash
pip install "blocky-lipsync[words] @ git+https://github.com/real-adi1806/blocky-lipsync"
```

## Use

```bash
blocky-lipsync fetch-rhubarb                                    # official Rhubarb 1.14.0 release (87 MB), size checked
blocky-lipsync demo -o blocky-demo --voice Daniel --no-words    # speech sample, timeline, measure, mp4 with sound
```

Output of the second command on an Apple M5 MacBook Pro (`--voice Daniel` is the macOS voice used for every number
below; without it `say` uses your default voice and the numbers shift a little):

```
timeline: 79 cues, 427 frames, check ok
open share (loudness reference): speech 0.8763, silence 0.1042; inside inserted gaps 0.0133
clip: blocky-demo/clip.mp4 {"frames": 427, "rendered": [0, 426], "visibility_keys": 165, "mismatched_frames": 0} in 15.7 s
```

On your own recording:

```bash
blocky-lipsync timeline speech.wav -t speech.txt -o timeline.json   # transcript is optional
blocky-lipsync check timeline.json
blocky-lipsync render timeline.json speech.wav -o clip.mp4 --gif clip.gif --blend face.blend
blocky-lipsync measure timeline.json --audio speech.wav             # open share in speech vs silence
```


## How it works

1. **Mouth cues.** [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync) returns cues (start, end, one of nine shapes; `X` is rest) from the audio and an optional transcript.
2. **Timeline.** Each frame `i` gets the shape of the cue covering time `i / fps`; `check` confirms the cues start at 0, run on without gaps or overlaps, and end with the audio.
3. **Optional gate.** `--words words.json` (made by `blocky-lipsync words` with mlx-whisper) forces rest outside the spoken words, each widened by 0.1 s.
4. **Face.** `blender_face.py` builds head, body, eyes and nine mouths from boxes, keys one mouth visible per frame, and `render` fails if any frame shows a different mouth than the timeline. ffmpeg joins frames and audio.

Timeline file (abridged):

```json
{
 "format": "blocky-lipsync/1", "fps": 30, "duration": 14.23, "frame_count": 427,
 "audio": "speech.wav",
 "rhubarb": {"version": "1.14.0", "recognizer": "pocketSphinx", "extended_shapes": "GHX", "transcript": true,
             "duration": 14.23},
 "gate": null,
 "cues": [{"start": 0.0, "end": 0.4, "shape": "X"}, {"start": 0.4, "end": 0.66, "shape": "F"}],
 "frames": ["X", "X", "X", "X", "X", "X", "X", "X", "X", "X", "X", "X", "F", "F", "F"]
}
```

## Results

One sample: four sentences from the macOS voice Daniel (en_GB, the default on the test Mac), joined by 0.8 s of digital silence, 14.23 s long, 427 frames
at 30 fps. Run on an Apple M5 MacBook Pro, macOS 27.2.1, Rhubarb 1.14.0, Blender 5.2.3, mlx-whisper 0.4.3. Open
means any shape except `X` (rest) and `A` (lips pressed).

Which frames count as speech? Three references, because each one is wrong in its own way:

- **Loudness**: 10 ms windows above -45 dBFS, pauses under 0.12 s merged. Fair here because the audio is clean
  synthetic speech with digital-zero pauses; it is weak on noisy recordings. Thresholds of -50 and -40 dBFS moved
  the edges by 30 ms or less.
- **Words**: whisper-medium word times. Its first word started at 0.00 s although the audio is silent until 0.50 s,
  and gaps between words inside a phrase count as silence, so its silence numbers come out high.
- **Inserted pauses**: the silences put in by construction (0.5 s before, 0.8 s between sentences, 0.6 s after),
  with 0.1 s trimmed off each edge.

| Rhubarb run | Speech frames open (loudness) | Silent frames open (loudness) | Same, 0.1 s band at each speech edge left out | Inside inserted pauses | Words of 0.15 s or more with an open frame |
|---|---|---|---|---|---|
| with transcript (default) | 248/283 = 87.6% | 15/144 = 10.4% | 1/108 = 0.9% | 1/75 | 33/33 |
| no transcript | 244/283 = 86.2% | 15/144 = 10.4% | 1/108 = 0.9% | 1/75 | 32/33 |
| `--recognizer phonetic` | 263/283 = 92.9% | 8/144 = 5.6% | 0/108 = 0% | 0/75 | 33/33 |
| with transcript, gated by words | 248/283 = 87.6% | 9/144 = 6.3% | 0/108 = 0% | 0/75 | 33/33 |

Against the whisper words instead, the default run had 82.2% of speech frames open and 17.0% of silent frames open.

Where the 15 open "silent" frames come from, read off the default timeline: 9 come just before speech starts and 6
are the first comma pause.

- **Anticipation.** At two of the four sentence starts the first shape began 0.10 and 0.12 s before the sound (an
  `F` at 0.40 s for speech starting at 0.50 s); at the other two it was within 0.02 s. The single open frame inside
  an inserted pause is one of these.
- **Short pauses.** There are two comma pauses of 0.20 s. Through the first the mouth stayed open (`B` on all six
  frames); in the second it closed for five of six frames.
- Apart from the first comma pause, every phrase start and end was within 0.12 s of the loudness edge.

Repeated runs of `demo` gave the identical timeline and the same numbers. The `--no-words` run under Use took 15.7 s.

The table, the 9 and 6 split and the phrase-edge figures come from `measure.json` written by `blocky-lipsync demo`,
and from `blocky-lipsync measure --audio speech.wav --plan speech.plan.json --words words.json` on the four timelines
from the commands in [Reproduce](#reproduce). The output files are not in this repo, and the words-based figures (the
Words column, the gated row, the whisper comparison) need whisper, so they are the author's runs and you can check them
only by running Reproduce. The -50 and -40 dBFS check and the whisper-small remark come from separate runs of the same tools.

The voice matters. The samples here use the macOS voice Daniel (en_GB), which is the default on the test Mac; on
that Mac, `say -v Samantha` gave 87.7%, 11.6% and 1.8% instead of 87.6%, 10.4% and 0.9%.

## Use it from Claude Code

```bash
claude plugin marketplace add real-adi1806/blocky-lipsync
claude plugin install blocky-lipsync@blocky-lipsync
```

The skill in [`skills/blocky-lipsync/`](skills/blocky-lipsync/) tells Claude when to use this tool, the exact
commands, how to read the output, and what not to claim (including that a tone or music has no speech to sync). It
still needs the `blocky-lipsync` command installed. Measured: on 3 tasks (18 graded runs with Haiku and Sonnet, in
[evals/skill/](evals/skill/RESULTS.md)) the skill did not change the graded result, because every run passed every
check with and without it; it did load on 3 of 3 matching requests and on 0 of 2 unrelated ones. The install lines
were tested from this folder, not from GitHub.

## Tests

Setup is under [Development](#development) (`pip install -e ".[test]"`, then `pytest`).

28 tests. Twelve are fast unit tests (timeline building, the checks, the gate, the scores, phrase edges across a
short pause, transcript matching, the loudness detector, a clean error for a non-WAV `--audio` file, and a zip with a
`../` path being refused). Eleven check the skill files (links, the commands and flags they name, the manifest, and the instruction not to render songs). Five make the
speech sample and run the real tools: the timeline passes `check`; no open frame inside the inserted pauses once 0.15 s is trimmed from each edge (the
anticipation above is why); at least 75% of speech frames open and at most 5% of silent frames open (loudness, 0.1 s
band); at least 90% of words with an open frame and a median phrase-edge error of 0.15 s or less against whisper
words (measured 0.09 s); and Blender showing exactly the timeline's shape on every frame (the test checks which
mouth is keyed visible, not the rendered pixels; a separate hash of the mouth pixels over all 427 frames, run by the author and not shipped, found one
distinct image per shape). The thresholds were set
after the first run, with room left. Run by the author against broken timelines (all open, all rest, everything 0.3 s late), each
breakage failed at least one test (not shipped as a script). Tests skip when `say`, Rhubarb, mlx-whisper or Blender is missing.

## Reproduce

Needs the `[words]` install line from [Install](#install) (Apple Silicon). Without it the first command stops with "word timings need mlx-whisper".

```bash
blocky-lipsync demo -o blocky-demo --voice Daniel && cd blocky-demo
blocky-lipsync timeline speech.wav -o no-transcript.json
blocky-lipsync timeline speech.wav --recognizer phonetic -o phonetic.json
blocky-lipsync timeline speech.wav -t transcript.txt --words words.json -o gated.json
blocky-lipsync measure phonetic.json --audio speech.wav --plan speech.plan.json --words words.json
```

## Limits

- Speech only. If you say the file is a song, backing track, instrumental or beat, the bundled Claude Code skill
  tells Claude not to render it: Rhubarb will still return cues for music (a synthetic melody gave 27 cues of 6 shapes), but
  they would follow loudness, not words. The command-line tool itself does not detect music.
- One sample, one synthetic voice, clean audio. Real recordings with breath, room noise or music will score
  differently, and the loudness reference will not work on them.
- Rhubarb's default recogniser is for English. Use `--recognizer phonetic` for other languages.
- The face switches between nine fixed mouths. There are no in-between shapes, no expressions and no head motion;
  the eyes blink every 3.1 s.
- Rhubarb's macOS build is an x86_64 binary, so on Apple Silicon it runs under Rosetta 2.
- `words` needs mlx-whisper, which runs on Apple Silicon only. Its first use downloads whisper-medium (1.5 GB).
  whisper-small is a third the size but, on this sample, ended phrases about 0.2 s early.
- The `demo` command needs macOS `say`. On other systems pass your own WAV to `timeline` and `render`.
- `measure --audio` reads 16-bit PCM WAV only. Convert other audio with ffmpeg first.
- One short real-voice clip (the GIF's) has been run through `timeline`, `check`, `render` and `measure --audio`.
  It was not studied beyond that, so the Results numbers still rest on the synthetic sample.

## Development

```bash
git clone https://github.com/real-adi1806/blocky-lipsync && cd blocky-lipsync
python3 -m venv .venv && . .venv/bin/activate && pip install -e ".[test]"
pytest
```

Tests that need `say`, Rhubarb, mlx-whisper or Blender skip themselves when the tool is missing, so on a plain Linux
box only the timeline and skill-file tests run. There is no linter configured.

## Similar tools

- [Blender Rhubarb Lipsync](https://github.com/scaredyfish/blender-rhubarb-lipsync) and its fork
  [Rhubarb Lip Sync NG](https://github.com/Premik/blender_rhubarb_lipsync_ng) are Blender add-ons that run Rhubarb
  from the Blender interface and key your own rig (pose library, shape keys, actions). If you are animating your
  own rig inside Blender, they fit better. This tool is command-line and headless, writes a plain JSON timeline
  other programs can read, comes with its own face, and measures how the mouth lines up with the speech.
- [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync) itself ships integrations for After Effects,
  Spine and Vegas, and does all the audio analysis here.

## Licences and content

- This repository: MIT (`LICENSE`), except `blocky_lipsync/blender_face.py`, which calls Blender's Python API and
  is GPL-3.0-or-later (`LICENSES/GPL-3.0-or-later.txt`), following Blender's licence guidance for scripts that use
  its API. Blender's manual says the GPL applies to Blender and not to the artwork you make with it.
- Rhubarb Lip Sync is MIT, with permissive third-party parts (its `LICENSE.md`). Its licence would allow bundling,
  but this repo does not ship it: `fetch-rhubarb` downloads the official 87 MB release instead.
- The demo voice is macOS `say`. Apple's macOS licence (section 2.F) allows system voices for personal, non-commercial
  projects and not for publishing, so keep `speech.wav` and `clip.mp4` on your machine. This repo ships no system-voice audio; the one audio file is the LibriVox excerpt below.
- The GIF in this README is not made from a system voice. It is the face saying 8.3 s (7.0 s to 15.3 s) of "Autumn"
  by John Clare, read by Ian King for LibriVox, from "Short Poetry Collection 173", taken from
  https://archive.org/download/spc173_1711_librivox/spc173_autumn_ik_128kb.mp3 (catalogue page:
  https://librivox.org/short-poetry-collection-173-by-various/). LibriVox releases its recordings into the public
  domain, and the Internet Archive item is marked Public Domain Mark 1.0. An mp3 copy of that 8.3 s excerpt is in this repo as `evals/skill/stress/fixtures/voice.mp3`. The GIF was made from the WAV that mp3 was encoded from, which is not shipped, so a timeline made from the mp3 differs on a few frames.
- Roblox: this repo ships no Roblox content, and Roblox's Terms of Use (section 3.4.1) say Roblox-owned content,
  which includes its avatar models, may be used outside Roblox only if Roblox expressly authorises it and the use
  follows its Name and Logo Guidelines.
