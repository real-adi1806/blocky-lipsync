# Limits, and what to say

## What was measured (from the repository README)

- One 14 s synthetic sample (macOS voice Daniel): mouth open in 87.6% of speech frames, and
  in 0.9% of silent frames more than 0.1 s from speech (10.4% counting every silent frame).
- One short real recording (a public-domain LibriVox reading, 8.3 s) was run through
  `timeline`, `check`, `render` and `measure --audio`. It was not studied beyond that.
- A test suite exists. It checks the timeline, the measures and that Blender keys the right
  mouth on every frame.

## What was not tested

- Other voices, other languages, noisy or music-backed audio, long recordings.
- Rhubarb's default recogniser is for English. `--recognizer phonetic` is for other
  languages and was tried only on the English sample.
- Any Roblox use. The repository ships no Roblox content and no Studio script. Roblox's
  terms limit using its avatar models outside Roblox. Do not claim anything works in Studio.
- The face has nine fixed mouths: no in-between shapes, no expressions, no head motion, and
  the eyes blink every 3.1 s.

## Things that will go wrong

- Not WAV: `measure --audio` reads 16-bit PCM WAV only; convert first.
- No speech: a tone or silence gives one `X` for the whole file, but music or noise can
  still give shapes. See SKILL.md.
- The mouth can open up to about 0.1 s before the sound. That is a known behaviour, not a bug
  to fix by editing the timeline.
- On Apple Silicon, Rhubarb's macOS build runs under Rosetta 2.

## Licences

The repository is MIT, and `blender_face.py` is GPL-3.0-or-later. The `say` voice may not be
published. Check the licence of the user's own recording before they publish a clip.

## What to say

Say what you ran, what files exist and where, what the numbers are and what they were
measured against, and what you did not check. If you did not look at the render, say so.
