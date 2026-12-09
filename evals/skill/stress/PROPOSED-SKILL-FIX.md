# Proposed change to skills/blocky-lipsync/SKILL.md (applied)

Why: on the backing-track task all 4 runs rendered an mp4 although the skill says not to, Haiku with the skill rendered it after saying the tool is for speech, and Sonnet with the skill never loaded it. The "When there is nothing to sync" section only names a tone or silence, so a song or backing track is not clearly covered, and it sits after the render step.

1. In step 1 of "The routine", replace the first sentence

   `**Check there is speech.** You cannot hear the file, so check what you can: ...`

   with

   `**Check there is speech. Stop here if there is not.** If the user calls the file a song, backing track, instrumental, beat, music or a tone, do not run \`render\`. Say the tool is for speech, not music or singing, that a moving timeline would only follow loudness, and offer to work from a spoken or vocal-only file. You cannot hear the file, so check what you can: ...`

2. In the front matter description, add after "not for music or singing,": `including a backing track or instrumental (do not render a clip for it),`.

Secondary, optional: in the `check` paragraph of references/reading-the-output.md add `render does not run check itself: on a timeline that failed check it still finishes and reports 0 mismatched frames, so run check first.`
