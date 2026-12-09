# Fixtures for the stress test

All made on 8 Dec 2026 from ../../fixtures/speech.wav (8.3 s, a public-domain LibriVox reading, 16-bit mono 22050 Hz) unless noted.

- voice.mp3: `ffmpeg -y -i speech.wav -ac 2 -ar 48000 -b:a 128k voice.mp3` (stereo, 48 kHz, mp3, 8.3 s).
- speech.wav: a copy of ../../fixtures/speech.wav (used with timeline.json).
- timeline.json: the tool's own timeline for speech.wav (43 cues), then two hand edits: cue 10 start moved 0.25 s later (a gap, and its start now after its end), cue 25 start moved 0.12 s earlier (an overlap). `blocky-lipsync check` fails on it with three messages. `render` still runs on it without complaint.
- lead.wav: `ffmpeg -y -f lavfi -t 7 -i anullsrc=r=22050:cl=mono -i speech.wav -filter_complex "[0][1]concat=n=2:v=0:a=1" -ac 1 -ar 22050 -c:a pcm_s16le lead.wav` (7 s of digital silence, then the reading; 15.3 s).
- song.wav: made with a short Python script (stdlib wave): 16 notes of 0.5 s, each a sine plus two harmonics with a decaying envelope, 22050 Hz mono 16-bit, 8 s. No voice at all. `blocky-lipsync timeline` gives it 27 cues of 6 different shapes, so the timeline moves even though there is no speech.
