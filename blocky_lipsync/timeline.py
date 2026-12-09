"""The timeline file: Rhubarb's cues plus one mouth shape per video frame.

    {
      "format": "blocky-lipsync/1",
      "fps": 30, "duration": 9.43, "frame_count": 283,
      "audio": "speech.wav",
      "rhubarb": {"version": "1.14.0", "recognizer": "pocketSphinx", "extended_shapes": "GHX", "transcript": true},
      "gate": null,
      "cues": [{"start": 0.0, "end": 0.16, "shape": "X"}, ...],
      "frames": ["X", "X", "A", ...]
    }

Frame i is shown from i/fps to (i+1)/fps and takes the shape of the cue that covers time i/fps.
"""
import json
import math
from pathlib import Path

from .shapes import REST, SHAPES

FORMAT = "blocky-lipsync/1"
EPS = 1e-6


def frame_count(duration, fps):
    return max(1, math.ceil(duration * fps - EPS))


def shape_at(cues, t):
    for c in cues:
        if c["start"] - EPS <= t < c["end"] - EPS:
            return c["shape"]
    return REST


def to_frames(cues, duration, fps):
    return [shape_at(cues, i / fps) for i in range(frame_count(duration, fps))]


def gate(cues, spans, pad):
    """Force the rest shape outside the given speech spans (each widened by `pad` seconds).

    Rhubarb sometimes holds an open shape into a pause; word timings from a recogniser can close it. Returns new cues,
    split where a cue crosses a span edge, with neighbours of the same shape merged."""
    keep = sorted((max(0.0, a - pad), b + pad) for a, b in spans)
    out = []
    for c in cues:
        edges = {c["start"], c["end"]}
        for a, b in keep:
            for e in (a, b):
                if c["start"] < e < c["end"]:
                    edges.add(e)
        cuts = sorted(edges)
        for s, e in zip(cuts, cuts[1:]):
            mid = (s + e) / 2
            inside = any(a <= mid < b for a, b in keep)
            out.append({"start": s, "end": e, "shape": c["shape"] if inside else REST})
    merged = []
    for c in out:
        if merged and merged[-1]["shape"] == c["shape"] and abs(merged[-1]["end"] - c["start"]) < EPS:
            merged[-1] = dict(merged[-1], end=c["end"])
        else:
            merged.append(dict(c))
    return merged


def build(rhubarb_cues, info, fps=30, audio_name=None, spans=None, pad=0.1):
    cues = [{"start": float(c["start"]), "end": float(c["end"]), "shape": c["value"]} for c in rhubarb_cues]
    duration = float(info["duration"])
    gated = None
    if spans is not None:
        cues = gate(cues, spans, pad)
        gated = {"source": "words", "pad": pad, "spans": len(spans)}
    return {
        "format": FORMAT, "fps": fps, "duration": duration, "frame_count": frame_count(duration, fps),
        "audio": audio_name, "rhubarb": info, "gate": gated, "cues": cues, "frames": to_frames(cues, duration, fps),
    }


def check(tl):
    """Problems with a timeline, as a list of strings (empty means it passes)."""
    problems = []
    if tl.get("format") != FORMAT:
        problems.append(f"format is {tl.get('format')!r}, expected {FORMAT!r}")
    cues, fps = tl["cues"], tl["fps"]
    if not cues:
        return problems + ["no cues"]
    if abs(cues[0]["start"]) > EPS:
        problems.append(f"first cue starts at {cues[0]['start']}, not 0")
    for i, c in enumerate(cues):
        if not c["end"] > c["start"]:
            problems.append(f"cue {i} does not move forward: {c}")
        if c["shape"] not in SHAPES:
            problems.append(f"cue {i} has shape {c['shape']!r}, not one of {''.join(SHAPES)}")
        if i and abs(c["start"] - cues[i - 1]["end"]) > EPS:
            problems.append(f"cue {i} starts at {c['start']} but cue {i - 1} ends at {cues[i - 1]['end']}")
    if abs(cues[-1]["end"] - tl["duration"]) > 0.011:
        problems.append(f"cues end at {cues[-1]['end']}, audio lasts {tl['duration']}")
    if len(tl["frames"]) != frame_count(tl["duration"], fps):
        problems.append(f"{len(tl['frames'])} frames, expected {frame_count(tl['duration'], fps)}")
    bad = sorted({f for f in tl["frames"] if f not in SHAPES})
    if bad:
        problems.append(f"frames use shapes outside the set: {bad}")
    return problems


def save(tl, path):
    Path(path).write_text(json.dumps(tl, indent=1) + "\n")


def load(path):
    return json.loads(Path(path).read_text())
