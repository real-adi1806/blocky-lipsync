# Reading the output

## The nine shapes

`A` to `F` are Rhubarb's six basic shapes. `G` and `H` are extended shapes. `X` is the rest
mouth used in pauses. `A` is lips pressed. In the tool's measures, "open" means any shape
except `X` and `A`.

## The timeline file

`format` is `blocky-lipsync/1`. It holds `fps`, `duration`, `frame_count`, the audio file
name, the Rhubarb settings, `cues` (start, end, shape) and `frames` (one letter per video
frame). Frame `i` takes the shape of the cue covering time `i / fps`. Other programs can read
it as plain JSON.

## check

`blocky-lipsync check timeline.json` prints a line such as `ok` when the cues start at 0, run
forward without gaps or overlaps, end with the audio and use only the nine letters. It does
not say the mouth matches the sound. A file of only `X` also passes.

## render

Prints the output path, then a JSON object with `frames`, `rendered`, `visibility_keys` and
`mismatched_frames`.
`mismatched_frames` must be 0. That counts keyed mouth visibility, not rendered pixels. The
mp4 has sound, the GIF does not.

## measure

`blocky-lipsync measure timeline.json --audio speech.wav` needs a 16-bit PCM WAV. It counts
"speech" as loud stretches of the audio (10 ms windows above -45 dBFS), so it works on
clean speech and not on music or noisy recordings. Fields:

- `by_loudness`: `speech_open_share` is the share of loud frames with an open mouth, and
  `silence_open_share` the share of quiet frames with an open mouth. Higher is better for the
  first, lower for the second.
- `by_loudness_guarded`: the same with a 0.1 s band at each speech edge left out, because the
  mouth often starts a little early. Use this one for the silence number.
- `loudness_runs`: for each loud run, how far the first and last shapes were from the sound
  edges, in seconds.

Always give the frame counts with a share (for example 173 of 181), say that "speech" came
from loudness, and say how many recordings it came from. A `measure` on a file with no speech
is not a score.
