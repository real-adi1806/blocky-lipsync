Snapshot of an early README, kept only as an eval record. Its claims (test count, "ships no audio", numbers) are out of date; the top-level README.md is current.

<h1 align="center">blocky-lipsync</h1>

<p align="center">
Speech audio in, a mouth-shape timeline (JSON) out, and a blocky Blender face that says it.<br>
On a 14 s test sample the mouth was open in 87.6% of speech frames and in 0.9% of silent frames more than 0.1 s<br>
from speech (10.4% counting every silent frame).
</p>

<p align="center">
<img alt="licence: MIT, one file GPL-3.0" src="https://img.shields.io/badge/licence-MIT%20%2B%201%20GPL%20file-blue">
<img alt="python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-blue">
<img alt="Blender 5.2" src="https://img.shields.io/badge/Blender-5.2-orange">
</p>

From a clone of this repo:

```bash
python3 -m venv .venv && . .venv/bin/activate \
  && pip install ".[words]" && blocky-lipsync fetch-rhubarb && blocky-lipsync demo -o blocky-demo --voice Daniel
```

That installs the tool in a virtual environment, downloads Rhubarb Lip Sync, makes a speech sample with macOS `say`,
works out the mouth shapes, renders the face in headless Blender and writes `blocky-demo/clip.mp4` with sound.
It needs `ffmpeg` and Blender (see Quick start). The first run is slow: the `[words]` extra pulls in torch and took
6 min 19 s to install on a test Mac, and the first `demo` downloads whisper-medium (1.5 GB). To skip whisper, add
`--no-words`. Without `--voice Daniel`, `say` uses your Mac's default voice, which may differ and give slightly
different numbers (see Measured).

<p align="center"><img src="docs/demo.gif" width="240" alt="the blocky face saying 8 seconds of a public-domain recording (no sound)">
&nbsp;&nbsp;<img src="docs/shapes.png" width="300" alt="the nine mouth shapes"></p>

The GIF is the face saying 8.3 s of a public-domain recording (credits under Licences and content), made with
`timeline` and `render`; it has no sound. The sheet is `blocky-lipsync sheet --size 720 -o shapes.png`.

## Quick start

You need Python 3.10 or later, `ffmpeg`, and Blender on `PATH` (or `BLENDER=/path/to/blender`).

```bash
pip install .                          # the core has no Python dependencies
pip install ".[words]"                 # optional: word timings with mlx-whisper (Apple Silicon)
blocky-lipsync fetch-rhubarb           # official Rhubarb 1.14.0 release: size checked, plus SHA-256 on macOS

blocky-lipsync timeline speech.wav -t speech.txt -o timeline.json   # transcript is optional
blocky-lipsync check timeline.json
blocky-lipsync render timeline.json speech.wav -o clip.mp4 --gif clip.gif --blend face.blend
blocky-lipsync measure timeline.json --audio speech.wav             # open share in speech vs silence
```

## How it works

1. **Mouth cues.** [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync) reads the audio (and the
   transcript, if given) and returns cues: start, end and one of nine shapes. `A` to `F` are Rhubarb's six basic
   shapes; `G`, `H` and `X` are its extended ones, and `X` is the rest shape used in pauses.
2. **Timeline.** Each video frame `i` gets the shape of the cue covering time `i / fps`. The file keeps the cues and
   the per-frame list, and `check` confirms the cues start at 0, run forward without gaps or overlaps, end with the
   audio, and use only the nine letters.
3. **Optional gate.** `--words words.json` forces the rest shape outside the spoken words (each widened by 0.1 s).
   `blocky-lipsync words` makes that file with mlx-whisper; with a transcript, the transcript's spelling is kept and
   whisper only supplies the times.
4. **Face.** `blender_face.py` builds a head, body, eyes and nine mouths from boxes (no imported meshes or textures).
   One mouth object is visible per frame, switched by keyframes on its visibility. Before rendering, the script steps
   through every frame and counts frames where the visible mouth is not the timeline's shape; `render` fails if that
   count is not 0. ffmpeg joins the frames and the audio.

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

## Measured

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

The whole demo (sample, cues, whisper, 427 frames at 360 px, mp4) took about 15 s on a warm run (14.6 to 14.8 s
in two reruns) with the whisper model already downloaded, and 20 to 30 s on the first run after install (21.3 s and
27.4 s measured). Repeated runs of `demo` gave the identical timeline and the same numbers.

The table, the 9 and 6 split and the phrase-edge figures come from `measure.json` written by `blocky-lipsync demo`,
and from `blocky-lipsync measure --audio speech.wav --plan speech.plan.json --words words.json` on the four timelines
from the commands in [Reproduce](#reproduce). The -50 and -40 dBFS check, the run time and the whisper-small
remark come from separate runs of the same tools.

The voice matters. The samples here use the macOS voice Daniel (en_GB), which is the default on the test Mac; on
that Mac, `say -v Samantha` gave 87.7%, 11.6% and 1.8% instead of 87.6%, 10.4% and 0.9%.

## Tests

```bash
pip install ".[words,test]" && pytest
```

17 tests. Twelve are fast unit tests (timeline building, the checks, the gate, the scores, phrase edges across a
short pause, transcript matching, the loudness detector, a clean error for a non-WAV `--audio` file, and a zip with a
`../` path being refused). Five make the
speech sample and run the real tools: the timeline passes `check`; no open frame inside the inserted pauses once 0.15 s is trimmed from each edge (the
anticipation above is why); at least 75% of speech frames open and at most 5% of silent frames open (loudness, 0.1 s
band); at least 90% of words with an open frame and a median phrase-edge error of 0.15 s or less against whisper
words (measured 0.09 s); and Blender showing exactly the timeline's shape on every frame (the test checks which
mouth is keyed visible, not the rendered pixels; a separate hash of the mouth pixels over all 427 frames found one
distinct image per shape). The thresholds were set
after the first run, with room left. Run against broken timelines (all open, all rest, everything 0.3 s late), each
breakage fails at least one test. Tests skip when `say`, Rhubarb, mlx-whisper or Blender is missing.

## Reproduce

```bash
blocky-lipsync demo -o blocky-demo --voice Daniel && cd blocky-demo
blocky-lipsync timeline speech.wav -o no-transcript.json
blocky-lipsync timeline speech.wav --recognizer phonetic -o phonetic.json
blocky-lipsync timeline speech.wav -t transcript.txt --words words.json -o gated.json
blocky-lipsync measure phonetic.json --audio speech.wav --plan speech.plan.json --words words.json
```

## Limits

- One sample, one synthetic voice, clean audio. Real recordings with breath, room noise or music will score
  differently, and the loudness reference will not work on them.
- Rhubarb's default recogniser is for English. Use `--recognizer phonetic` for other languages.
- The face switches between nine fixed mouths. There are no in-between shapes, no expressions and no head motion;
  the eyes blink every 3.1 s.
- Rhubarb's macOS build is an x86_64 binary, so on Apple Silicon it runs under Rosetta 2.
- `words` needs mlx-whisper, which runs on Apple Silicon only. Its first use downloads whisper-medium (1.5 GB).
  whisper-small is a third the size but, on this sample, ended phrases about 0.2 s early.
- The demo needs macOS `say`. On other systems pass your own WAV to `timeline` and `render`.
- `measure --audio` reads 16-bit PCM WAV only. Convert other audio with ffmpeg first.
- One short real-voice clip (the GIF's) has been run through `timeline`, `check`, `render` and `measure --audio`.
  It was not studied beyond that, so the Measured numbers still rest on the synthetic sample.

## Licences and content

- This repository: MIT (`LICENSE`), except `blocky_lipsync/blender_face.py`, which calls Blender's Python API and
  is GPL-3.0-or-later (`LICENSES/GPL-3.0-or-later.txt`), following Blender's licence guidance for scripts that use
  its API. Blender's manual says the GPL applies to Blender and not to the artwork you make with it.
- Rhubarb Lip Sync is MIT, with permissive third-party parts (its `LICENSE.md`). Its licence would allow bundling,
  but this repo does not ship it: `fetch-rhubarb` downloads the official 87 MB release instead.
- The demo voice is macOS `say`. Apple's macOS licence (section 2.F) allows system voices for personal, non-commercial
  projects and not for publishing, so keep `speech.wav` and `clip.mp4` on your machine. This repo ships no audio.
- The GIF in this README is not made from a system voice. It is the face saying 8.3 s (7.0 s to 15.3 s) of "Autumn"
  by John Clare, read by Ian King for LibriVox, from "Short Poetry Collection 173", taken from
  https://archive.org/download/spc173_1711_librivox/spc173_autumn_ik_128kb.mp3 (catalogue page:
  https://librivox.org/short-poetry-collection-173-by-various/). LibriVox releases its recordings into the public
  domain, and the Internet Archive item is marked Public Domain Mark 1.0. The audio itself is not in this repo.
- Roblox: this repo ships no Roblox content, and Roblox's Terms of Use (section 3.4.1) say Roblox-owned content,
  which includes its avatar models, may be used outside Roblox only if Roblox expressly authorises it and the use
  follows its Name and Logo Guidelines.

## Similar tools

- [Blender Rhubarb Lipsync](https://github.com/scaredyfish/blender-rhubarb-lipsync) and its fork
  [Rhubarb Lip Sync NG](https://github.com/Premik/blender_rhubarb_lipsync_ng) are Blender add-ons that run Rhubarb
  from the Blender interface and key your own rig (pose library, shape keys, actions). If you are animating your
  own rig inside Blender, they fit better. This tool is command-line and headless, writes a plain JSON timeline
  other programs can read, comes with its own face, and measures how the mouth lines up with the speech.
- [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync) itself ships integrations for After Effects,
  Spine and Vegas, and does all the audio analysis here.
