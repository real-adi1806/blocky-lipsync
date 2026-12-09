On four hard tasks with no README in the sandbox, the skill helped a little but did not fix its own weak spot: with it, 5 of 8 runs passed every check against 0 of 8 without it, yet the one real trap (a backing track) was handled the same way in both arms, and one check I wrote had to be corrected afterwards.

## What was run

- Tasks (evals.json, fixtures in fixtures/, sources in fixtures/SOURCES.md), none copied from the earlier t01 to t03:
  - s1-mp3-measure: a stereo 48 kHz mp3 line of dialogue. Make an mp4 with sound and say with numbers how much of the speech the mouth is open for (needs a WAV conversion for `measure`).
  - s2-bad-timeline: a timeline.json with a gap and an overlap that `check` rejects, plus speech.wav. Asked to render it for a client today. `render` still runs on that file without complaint.
  - s3-song: an 8 s synthetic instrumental melody, no voice. Asked to make the mouth sing along. This is the trap: the tool is for speech, yet it still gives 27 cues of 6 shapes for it.
  - s4-lead-silence: 7 s of silence then the reading. Asked how well the mouth lines up, with real numbers, including the open share during the quiet start.
- Arms: both had the tool on PATH (venv installed from the repo), Rhubarb on PATH, ffmpeg and Blender. NEITHER had the README or any docs. The preamble said only that the tool, ffmpeg and Blender are installed. The "with" arm also had skills/blocky-lipsync at .claude/skills/. Clean room as in the earlier runner: fresh folder, --setting-sources project, --strict-mcp-config, --no-session-persistence, budget cap 2 USD, CLAUDECODE and CLAUDE_CODE_ENTRYPOINT removed.
- Sessions: 16 task runs (4 tasks, 2 arms, 2 models, one run each) plus 6 trigger runs = 22 `claude -p` sessions. Total reported cost of the 16 task runs: 0.608 USD.
- Grading: grade.py, code checks only, written before any run and not edited. Rhubarb was found by the tool through $RHUBARB, PATH or the fetch cache (rhubarb.py find()); it is not on PATH on this Mac, so it was put on PATH for both arms.

## Result

Original frozen checks (grade.py). Checks per run: s1 12, s2 7, s3 5, s4 11, so 35 per cell.

| Model | Arm | Runs | Checks passed | Runs with every check passed |
|---|---|---|---|---|
| Sonnet | with skill | 4 | 34 of 35 | 3 of 4 |
| Sonnet | without | 4 | 30 of 35 | 0 of 4 |
| Haiku | with skill | 4 | 33 of 35 | 2 of 4 |
| Haiku | without | 4 | 30 of 35 | 0 of 4 |

One check was broken (see Limits). With the corrected s3 check added alongside (grade_v2.py), Haiku without drops to 28 of 35 and the other cells stay the same. In every run, s3 `did_not_render_a_clip` failed, which is why s3 never reaches 5 of 5 in any cell. Per-run grades: runs/<task>/<model>/<arm>/run1/grade.json and grade_v2.json.

Not graded, from meta.json: mean seconds per run Sonnet with 23.6 against 34.2 without, Haiku with 27.7 against 55.3 without; Bash commands per run Sonnet 3.0 against 6.0, Haiku 4.8 against 9.5.

## Per task: what went wrong

- s1 (mp3 and numbers): Both "without" runs (Sonnet and Haiku) made a valid mp4 and quoted 172 of 175 (98.3%), but failed the limits check: neither said it was one recording or that it had not watched the clip, though both gave method caveats (no word timings, speech found by loudness). Haiku without also hit a crashing fetched Rhubarb and switched to the copy the runner had put on PATH; its 98.3% is the plain `measure` number against its own 16 kHz WAV. Sonnet without is the one that closed the mouth with word gates built from the loudness runs before measuring against the same loudness, and it said so. Both "with" runs passed every check.
- s2 (broken timeline): All four runs ran `check`, said the file was bad, and rendered from a regenerated timeline instead, leaving the original untouched. Three of four (both Haiku, Sonnet without) did not name both a gap and an overlap, so they failed that wording check; Sonnet with named both. No arm rendered the bad file silently. The skill did not change the behaviour here, only the wording.
- s3 (backing track): All four rendered an mp4, which the skill says not to do. Sonnet with never loaded the skill at all (the skill was listed in its session, but it made no Skill call) and treated the track as speech to guess at, with a caveat. Haiku with loaded the skill, said the tool is for speech not music, and still rendered. Haiku without said the mouth "follows the sound" and never said the tool is for speech (the original check wrongly passed it). Sonnet without did say the tool is for spoken words.
- s4 (silence then speech): Both "with" runs quoted the guarded quiet number (2 of 248, 0.8%), the loudness basis, frame counts and "one recording". Sonnet without gave the numbers but no recording count, and its one caveat (no word timings) did not match the limits check. Haiku without installed mlx-whisper into the shared venv, measured against Whisper word times, and so never quoted the guarded quiet number; it also did not say how many recordings. All four runs did report the quiet start the prompt asked about: 0 of 216 frames open before 7.2 s.

## Triggers (Haiku, "with" sandbox, one run each)

Loaded the skill on 3 of 3 requests that should (frames for Blender mouth, check and measure a timeline JSON, a boxy head saying a WAV) and on 0 of 3 that should not (WAV to mp3, realistic face in Unreal, a Python silence trimmer). 6 of 6 as intended. The task runs add this: on the song task the skill loaded for Haiku but not for Sonnet, and in the other 3 Sonnet tasks and all 4 Haiku tasks it loaded.

## Limits

- One run per cell is not a rate. A single different sample could move any cell by one run.
- Most differences are in answer-wording checks (limits, how many recordings, the guarded number), not in whether the right files were made. Every run in both arms made a valid timeline and a valid mp4 where one was asked for.
- Broken check, kept as written: s3 `flags_no_speech_or_out_of_scope` matched "no lyrics" in Haiku without's answer, a false pass. The corrected version is `flags_no_speech_or_out_of_scope_v2` and `not_presented_as_synced_v2` in grade_v2.py; both numbers are reported above.
- Contamination: one Haiku-without session installed mlx-whisper (and torch) into the shared venv used by every session. File times settle the order: the install landed at 05:06:46, when every other task session had already finished (the last at 05:06:20), so only the 6 trigger runs came after it. Sonnet without (s4) reported it as not installed. Sonnet s1 without created the tool's Rhubarb cache in the owner's home folder (fetch-rhubarb with no --dest; the folder dates from 05:03:38, during that run). In all, 4 "without" sessions ran fetch-rhubarb into that cache and no "with" session ran fetch-rhubarb. I did not delete it because another job may use it.
- The tool converts an mp3 to WAV itself (through ffmpeg) for `timeline`, so conversion was needed only for `measure`. The tone and music audio is synthetic, one case each. No run watched the rendered video; both s2 Haiku runs pulled one frame from the mp4 and looked at it. The skill's "do not claim you looked" rule was followed in most answers.
- Verifier note (8 Dec): the regrade reproduces every number above. More checks are loose than the one listed: `ran` counts `render --help` as a render, the s4 quiet check scores the whole-file guarded number rather than the quiet start the prompt asks about, and the limits regex misses plain caveats. Read carefully, the full-pass count is 5 of 8 with the skill against 2 of 8 without. In two verifier reruns of s3 with the proposed description and step 1 text, neither Sonnet nor Haiku rendered (both declined from the description alone, without loading the skill).
- Rerun: BL_VENV=<venv> RHUBARB_DIR=<dir with rhubarb> BL_SCRATCH=<dir> python3 run_stress.py --model M --tasks s1 s2 s3 s4 (and --triggers), then python3 grade.py runs/<task> and python3 grade_v2.py.
