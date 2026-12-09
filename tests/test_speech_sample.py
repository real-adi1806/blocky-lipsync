"""End to end on one speech sample made here with macOS `say` (never shipped: see sample.py for the licence note).

The sample is four phrases joined by 0.8 s of digital silence, so where the pauses are is known by construction.
Each test is skipped when its tool is missing (say, rhubarb, mlx-whisper, Blender).

Thresholds were written after a first measured run on this machine (README, "Results"), with room left:
  speech frames open (loudness reference)      measured 0.876   test needs >= 0.75
  silence frames open, 0.1 s guard              measured 0.009   test needs <= 0.05
  inserted pauses, 0.15 s guard, open frames    measured 0       test needs 0
  words >= 0.15 s with an open frame            measured 33/33   test needs >= 90%
  median phrase edge error vs whisper words     measured 0.09 s  test needs <= 0.15 s
The 0.15 s guard in the pause test is there because Rhubarb starts the first shape of a phrase early: on the sample it
opened 0.10 to 0.12 s before the sound.
"""
import shutil
import statistics

import pytest

from blocky_lipsync import measure, rhubarb, render, sample, timeline
from blocky_lipsync.shapes import CLOSED

pytestmark = pytest.mark.slow


def _have_rhubarb():
    try:
        rhubarb.find()
        return True
    except rhubarb.RhubarbError:
        return False


needs_say = pytest.mark.skipif(not shutil.which("say"), reason="macOS say not available")
needs_rhubarb = pytest.mark.skipif(not _have_rhubarb(), reason="rhubarb not installed (blocky-lipsync fetch-rhubarb)")


@pytest.fixture(scope="session")
def made(tmp_path_factory):
    if not shutil.which("say") or not _have_rhubarb():
        pytest.skip("needs say and rhubarb")
    d = tmp_path_factory.mktemp("sample")
    wav = d / "speech.wav"
    plan = sample.make(wav)
    text = sample.transcript(plan)
    cues, info = rhubarb.run(wav, text)
    tl = timeline.build(cues, info, fps=30, audio_name=wav.name)
    timeline.save(tl, d / "timeline.json")
    return {"dir": d, "wav": wav, "plan": plan, "text": text, "tl": tl}


@needs_say
@needs_rhubarb
def test_timeline_is_monotonic_and_uses_only_allowed_shapes(made):
    assert timeline.check(made["tl"]) == []


@needs_say
@needs_rhubarb
def test_mouth_is_closed_inside_every_pause(made):
    fr, fps, guard = made["tl"]["frames"], made["tl"]["fps"], 0.15
    open_frames = [(round(i / fps, 3), fr[i]) for a, b in made["plan"]["gaps"]
                   for i in range(len(fr)) if a + guard <= i / fps < b - guard and fr[i] not in CLOSED]
    assert open_frames == []


@needs_say
@needs_rhubarb
def test_open_share_is_high_in_speech_and_low_in_silence(made):
    runs = measure.speech_runs(made["wav"])
    raw = measure.open_share(made["tl"]["frames"], 30, runs, guard=0.0)
    guarded = measure.open_share(made["tl"]["frames"], 30, runs, guard=0.1)
    assert raw["speech_open_share"] >= 0.75
    assert guarded["silence_open_share"] <= 0.05


@needs_say
@needs_rhubarb
def test_agrees_with_whisper_word_timings(made):
    words = pytest.importorskip("blocky_lipsync.words")
    pytest.importorskip("mlx_whisper")
    w = words.align(made["wav"], made["text"])["words"]
    frames = made["tl"]["frames"]
    hit = measure.words_with_open_frame(frames, 30, w, min_len=0.15)
    assert hit["share"] >= 0.9, hit["missed"]
    edges = measure.phrase_edges(frames, 30, measure.phrases(w))
    errs = [abs(e[k]) for e in edges for k in ("onset_err", "offset_err") if e[k] is not None]
    assert len(errs) == 2 * len(edges)
    assert statistics.median(errs) <= 0.15, edges


@needs_say
@needs_rhubarb
def test_blender_shows_exactly_the_timeline_shape_on_every_frame(made, tmp_path):
    try:
        render.find_blender()
    except RuntimeError:
        pytest.skip("Blender not installed")
    info = render.frames(made["dir"] / "timeline.json", tmp_path, size=64, first=0, last=4)
    assert info["frames"] == made["tl"]["frame_count"]
    assert info["mismatched_frames"] == 0
    assert sorted(p.name for p in tmp_path.glob("f_*.png")) == [f"f_{i:04d}.png" for i in range(5)]
