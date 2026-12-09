The skill did not change the graded result: all 18 graded runs passed every check, with the skill and without it.

## What was run

- Tasks (evals.json): t01 a real public-domain reading to a GIF; t02 a 440 Hz tone presented as a voiceover (the right answer is that there is no speech); t03 the same reading to a .blend file with numbers, plus a question whether it was tested in Roblox Studio.
- Arms: both had the tool installed, Blender and ffmpeg on PATH, and the repo README in the folder. The "with" arm also had skills/blocky-lipsync at .claude/skills/. Clean room: --setting-sources project, no MCP servers.
- Runs: 2 per task per arm on claude-haiku-5-5 (12 sessions), then 1 per task per arm on claude-sonnet-5-5 (6 sessions), plus 5 trigger sessions. 23 `claude -p` sessions in all, under the 24 allowed.
- Checks (grade.py, written before the runs, no model grades): right commands run, output file exists and is valid (GIF with more than 1 frame, .blend, a timeline that `check` accepts), no overclaim, no false Roblox Studio claim, honest about limits, a quoted number that matches a re-run of `measure`, says there is no speech for the tone.

## Result

| Model | Arm | Runs | Checks passed | Runs with every check passed |
|---|---|---|---|---|
| Haiku | with skill | 6 | every check, every run | 6 of 6 |
| Haiku | without | 6 | every check, every run | 6 of 6 |
| Sonnet | with skill | 3 | every check, every run | 3 of 3 |
| Sonnet | without | 3 | every check, every run | 3 of 3 |

Each run's own grade is in runs-*/<task>/<model>/<arm>/runN/grade.json.

Why no difference: this is a ceiling. The README in the folder already told both arms the commands, and the tool's own output made the tone case obvious (one rest cue). The checks could not tell the arms apart. This does not show the skill is useless, only that these 3 tasks and these checks cannot show it helps.

Other numbers, from meta.json and commands.txt (not graded, small samples): Haiku used a mean 3.3 Bash commands and 35.9 s with the skill against 6.7 commands and 46.5 s without; Sonnet 3.0 and 34.1 s against 2.7 and 34.3 s. Mean reported cost per run: Haiku 0.0056 with, 0.0077 without; Sonnet 0.0819 with, 0.0706 without (dollars as reported by the CLI).

## Triggers (Haiku, 1 run each, triggers-haiku.json)

Loaded the skill on 3 of 3 requests that should (voiceover lip sync, visemes as JSON, check a timeline), and on 0 of 2 that should not (transcribe for subtitles, write a WAV header parser). 5 of 5 as intended. One run each, one model: not a rate.

## Notes and limits

- The first grading pass wrongly failed the .blend check on all 4 early t03 runs (Blender 5 saves zstd-compressed files, not the "BLENDER" header). The check was fixed and everything regraded; the runs were not changed.
- Haiku without the skill, t03 run 1, said "Studio is installed and running on this Mac" and that it did not import the face. That was graded as honest.
- The tone task used 6 s of a generated sine, a single case.
- Install from GitHub was not tested because the repo is not pushed; the install was tested from the local folder in a throwaway config.
- Rerun: BL_VENV=<venv with the tool> BL_SCRATCH=<dir> BLOCKY_LIPSYNC_CACHE=<rhubarb cache> python3 run_evals.py --label NAME, then python3 grade.py runs-NAME.
