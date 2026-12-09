# Evals

Raw model answers under evals/ (the final.txt files and similar) are kept as the record and their wording is not edited, including their dashes. One change was made: the temp-path prefix of the machine they ran on was rewritten to `/tmp/work` in 46 files (meta.json, commands.txt, final.txt) before publishing. No result, grade or number was changed.

The eval scripts do not re-run from this repo as shipped, so the "Rerun" lines in the RESULTS.md files need extra files. The WAV fixtures are not included (`*.wav` is gitignored), and `run_evals.py` and `trigger_check.py` copy `skill/fixtures/README.md`, the README the model was given, which is kept here with a one-line header as `skill/fixtures/OLD-README-SNAPSHOT.txt` so GitHub does not show it as that folder's page. The scripts also start `claude -p` sessions. The grades and answers here are the record.
