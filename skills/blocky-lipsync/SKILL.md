---
name: blocky-lipsync
description: Make a blocky, boxy cartoon character's mouth move in time with a spoken voice recording, using the blocky-lipsync command-line tool. It turns a speech audio file (WAV) into mouth cues from Rhubarb Lip Sync, checks the timeline, and renders the blocky Blender face saying it as an mp4 with sound, a silent GIF or a .blend scene. Use when someone has a voice recording, dialogue, narration or voiceover and wants lip sync, mouth shapes, visemes, mouth frames or a talking blocky face for a Blender character, a Roblox style avatar or a short clip, or wants to know how well the mouth lines up with the speech. Also use when a lip sync timeline JSON needs checking or measuring. Not for music or singing, including a backing track or instrumental (do not render a clip for it), not for realistic faces, not for facial rigs other than this blocky one, not for making or cloning a voice, not for speech to text or captions alone, and not for audio with no speech in it.
---

# blocky-lipsync

`blocky-lipsync` turns speech audio into a mouth-shape timeline (JSON) with Rhubarb Lip Sync,
then renders a blocky Blender face that says it. The timeline is the main product. The face,
the mp4 and the GIF are one way to look at it.

## Setup

Run `blocky-lipsync --help`. If the command is missing, or `fetch-rhubarb` has never run,
read [references/setup.md](references/setup.md) first. Rendering needs `ffmpeg` and Blender
on `PATH`. Say what you had to install.

## The routine

1. **Check there is speech. Stop here if there is not.** If the user calls the file a song,
   a backing track, an instrumental, a beat, music, a tone, or a voice over a backing track, do not
   run `render`. Say why: the lip-sync engine reads speech, and on music it gives random mouth
   shapes that only follow loudness, so the clip would look like lip sync and be nothing of the
   kind. Offer to work from a spoken or vocal-only file instead. You cannot hear the file, so
   check what you can: it is a voice recording, not music, a tone or silence (its name, what the user said, its length). The tool reads WAV. Convert other formats
   with ffmpeg to 16-bit mono WAV first (22050 Hz is enough).

2. **Make the timeline.** Add a transcript only if the user has the exact words; it helps
   Rhubarb pick shapes.

   ```bash
   blocky-lipsync timeline speech.wav -o timeline.json
   blocky-lipsync timeline speech.wav -t speech.txt -o timeline.json   # with a transcript
   blocky-lipsync timeline speech.wav --recognizer phonetic -o timeline.json   # not English
   ```

3. **Check it.** A failed check means the file cannot be rendered or trusted.

   ```bash
   blocky-lipsync check timeline.json
   ```

4. **Look at it.** Render, and open the result if you can.

   ```bash
   blocky-lipsync render timeline.json speech.wav -o clip.mp4 --gif clip.gif --blend face.blend
   ```

   `-o` is required and is the mp4 with sound. `--gif` is silent. `--blend` keeps the
   keyed scene. The render fails by itself if the visible mouth ever differs from the
   timeline, so a finished render means that count was 0.

5. **Measure only when asked how well it lines up.**

   ```bash
   blocky-lipsync measure timeline.json --audio speech.wav
   ```

   Read [references/reading-the-output.md](references/reading-the-output.md) before quoting
   any number from it.

## When there is nothing to sync

A steady tone or silence gives a timeline that is one rest shape (`X`) for the whole file,
and `check` still says `ok`. That is a correct answer, not a bug. Music or noise can still
give mouth shapes (a 4 s synthetic melody gave 16 cues), so a moving timeline does not prove
there is speech. When there is none, tell the user there is no speech to sync, show the
shape count, and do not render a clip and call it lip sync. Do not read the `measure` output
of such a file as a score: its loudness test counts a loud tone as speech.

## What not to claim

- Do not say it was tested on your user's recording, your user's voice, other languages or
  noisy audio. It was measured on one synthetic voice and looked at on one short real
  recording. See [references/limits-and-claims.md](references/limits-and-claims.md).
- Do not call the mouth "accurate", "perfect" or "natural". Say what the numbers are and what
  they were measured against.
- The tool ships no Roblox content and no Roblox Studio script. Never say anything was run or
  tested in Roblox Studio. The output is JSON cues plus a Blender face.
- Do not claim you looked at a render you did not open.
- Say which files you made and their paths, and which commands you actually ran.

## Reference files

- [references/setup.md](references/setup.md): install, the Rhubarb download, Blender and ffmpeg.
- [references/reading-the-output.md](references/reading-the-output.md): the timeline file, `check`, `measure`.
- [references/limits-and-claims.md](references/limits-and-claims.md): what was and was not tested, licences, what to say instead.
