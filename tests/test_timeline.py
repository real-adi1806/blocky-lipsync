"""Unit tests: no Rhubarb, Blender or whisper needed."""
import array
import io
import math
import wave
import zipfile

import pytest

from blocky_lipsync import measure, rhubarb, timeline, words
from blocky_lipsync.shapes import CLOSED, OPEN, SHAPES

INFO = {"version": "test", "recognizer": "pocketSphinx", "extended_shapes": "GHX", "transcript": False}


def cues(*rows):
    return [{"start": a, "end": b, "value": v} for a, b, v in rows]


def test_shape_sets_split_cleanly():
    assert set(SHAPES) == OPEN | CLOSED
    assert not OPEN & CLOSED
    assert CLOSED == {"X", "A"}


def test_frames_sample_the_cue_at_each_frame_start():
    tl = timeline.build(cues((0, 0.1, "X"), (0.1, 0.2, "C"), (0.2, 0.3, "A")), dict(INFO, duration=0.3), fps=10)
    assert tl["frames"] == ["X", "C", "A"]
    assert timeline.check(tl) == []


def test_frame_count_rounds_up_partial_frames():
    assert timeline.frame_count(1.0, 30) == 30
    assert timeline.frame_count(1.01, 30) == 31


def test_check_catches_backwards_gaps_and_unknown_shapes():
    tl = timeline.build(cues((0, 0.2, "X"), (0.2, 0.4, "C")), dict(INFO, duration=0.4), fps=10)
    tl["cues"][1] = {"start": 0.25, "end": 0.2, "shape": "Q"}
    tl["frames"][2] = "Z"
    problems = " ".join(timeline.check(tl))
    assert "does not move forward" in problems
    assert "not one of" in problems
    assert "starts at 0.25" in problems
    assert "outside the set" in problems


def test_gate_closes_the_mouth_outside_speech_and_keeps_it_inside():
    raw = cues((0, 1.0, "C"), (1.0, 2.0, "D"))
    gated = timeline.gate([{"start": c["start"], "end": c["end"], "shape": c["value"]} for c in raw],
                          spans=[(0.4, 0.6)], pad=0.1)
    tl = {"format": timeline.FORMAT, "fps": 10, "duration": 2.0, "cues": gated,
          "frames": timeline.to_frames(gated, 2.0, 10)}
    assert timeline.check(tl) == []
    assert tl["frames"][:3] == ["X", "X", "X"]          # 0.0 to 0.29 is outside 0.3..0.7
    assert tl["frames"][3:7] == ["C"] * 4              # 0.3 to 0.69 is inside
    assert set(tl["frames"][7:]) == {"X"}


def test_open_share_counts_speech_and_silence_and_skips_the_guard_band():
    frames = ["X", "X", "C", "C", "C", "B", "X", "X", "X", "X"]   # 10 fps
    r = measure.open_share(frames, 10, [(0.2, 0.5)], guard=0.0)
    assert (r["speech_frames"], r["speech_open"]) == (3, 3)
    assert (r["silence_frames"], r["silence_open"]) == (7, 1)
    g = measure.open_share(frames, 10, [(0.2, 0.5)], guard=0.1)
    assert (g["silence_frames"], g["silence_open"]) == (5, 0)


def test_phrases_split_at_long_pauses():
    w = [{"w": "a", "start": 0.0, "end": 0.2}, {"w": "b", "start": 0.3, "end": 0.5}, {"w": "c", "start": 1.2, "end": 1.4}]
    assert measure.phrases(w, max_gap=0.3) == [(0.0, 0.5), (1.2, 1.4)]


def test_phrase_edges_do_not_borrow_frames_across_a_short_pause():
    # 10 fps: phrase one 0.0-0.5 is open, a 0.2 s pause is closed, phrase two 0.7-1.0 opens at 0.8
    frames = ["C"] * 5 + ["X", "X", "X", "C", "C"]
    one, two = measure.phrase_edges(frames, 10, [(0.0, 0.5), (0.7, 1.0)], search=0.3)
    assert one["offset_err"] == 0.0
    assert two["onset_err"] == 0.1          # not -0.3, which a plain 0.3 s window would report


def test_word_matching_keeps_script_spelling_and_fills_missed_words():
    heard = [{"w": "hello", "start": 0.1, "end": 0.4}, {"w": "world", "start": 0.9, "end": 1.2}]
    out, matched = words.match(["Hello,", "big", "world."], heard)
    assert matched == 2
    assert [w["w"] for w in out] == ["Hello,", "big", "world."]
    assert out[1]["start"] == 0.4 and out[1]["end"] == 0.9


def _tone_wav(path, rate=16000):
    """0.5 s silence, 0.5 s of a 220 Hz tone, 0.5 s silence."""
    pcm = array.array("h", [0] * (rate // 2))
    pcm.extend(int(8000 * math.sin(2 * math.pi * 220 * i / rate)) for i in range(rate // 2))
    pcm.extend([0] * (rate // 2))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())


def test_speech_runs_find_the_loud_stretch(tmp_path):
    p = tmp_path / "tone.wav"
    _tone_wav(p)
    runs = measure.speech_runs(p)
    assert len(runs) == 1
    a, b = runs[0]
    assert abs(a - 0.5) <= 0.011 and abs(b - 1.0) <= 0.011


def test_speech_runs_gives_a_clean_error_for_a_file_that_is_not_16_bit_wav(tmp_path):
    p = tmp_path / "not-audio.wav"
    p.write_bytes(b"not a wav file")
    with pytest.raises(RuntimeError, match="16-bit PCM WAV"):
        measure.speech_runs(p)


def test_fetch_refuses_zip_entries_that_escape_the_folder(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../evil.txt", "x")
    with zipfile.ZipFile(buf) as zf, pytest.raises(rhubarb.RhubarbError):
        rhubarb._safe_extract(zf, tmp_path / "dest")
    assert not (tmp_path / "evil.txt").exists()
