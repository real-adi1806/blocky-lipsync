"""How well a timeline follows the speech: open-mouth share in speech and in silence, per-word and per-phrase checks.

Open means any shape except X (rest) and A (lips pressed). A frame at time i/fps counts as speech when it lies inside a
word span, and as silence when it lies outside every word span widened by `guard` seconds. Frames in the guard band
count as neither, so a mouth that opens a little before a word or closes a little after it is not scored as wrong.
"""
import array
import math
import wave

from .shapes import is_open


def speech_runs(wav_path, threshold_db=-45.0, window=0.01, merge_gap=0.12):
    """Where the audio is louder than threshold_db (dBFS), in `window` steps, with pauses shorter than merge_gap
    seconds merged. A fair reference for clean, noise-free speech such as the demo's; weak on noisy recordings."""
    try:
        with wave.open(str(wav_path)) as w:
            if w.getsampwidth() != 2:
                raise RuntimeError(f"{wav_path}: measure --audio reads 16-bit PCM WAV only")
            rate, ch = w.getframerate(), w.getnchannels()
            pcm = array.array("h", w.readframes(w.getnframes()))[::ch]
    except (wave.Error, EOFError) as ex:
        raise RuntimeError(f"{wav_path}: measure --audio reads 16-bit PCM WAV only ({ex})") from ex
    n = max(1, int(window * rate))
    runs, start = [], None
    for k, i in enumerate(range(0, len(pcm) - n + 1, n)):
        rms = math.sqrt(sum(x * x for x in pcm[i:i + n]) / n)
        loud = rms > 0 and 20 * math.log10(rms / 32768) > threshold_db
        if loud and start is None:
            start = k * window
        elif not loud and start is not None:
            runs.append([start, k * window])
            start = None
    if start is not None:
        runs.append([start, len(pcm) / rate])
    merged = []
    for a, b in runs:
        if merged and a - merged[-1][1] < merge_gap:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    return [(round(a, 3), round(b, 3)) for a, b in merged]


def _inside(t, spans):
    return any(a <= t < b for a, b in spans)


def open_share(frames, fps, spans, guard=0.0):
    wide = [(a - guard, b + guard) for a, b in spans]
    sp_n = sp_open = si_n = si_open = 0
    for i, shape in enumerate(frames):
        t = i / fps
        if _inside(t, spans):
            sp_n += 1
            sp_open += is_open(shape)
        elif not _inside(t, wide):
            si_n += 1
            si_open += is_open(shape)
    return {
        "guard_s": guard,
        "speech_frames": sp_n, "speech_open": sp_open,
        "speech_open_share": round(sp_open / sp_n, 4) if sp_n else None,
        "silence_frames": si_n, "silence_open": si_open,
        "silence_open_share": round(si_open / si_n, 4) if si_n else None,
    }


def words_with_open_frame(frames, fps, words, min_len=0.0):
    """Share of words (at least min_len seconds long) during which at least one frame shows an open mouth."""
    hits = total = 0
    missed = []
    for w in words:
        if w["end"] - w["start"] < min_len:
            continue
        total += 1
        lo, hi = w["start"], w["end"]
        if any(is_open(frames[i]) for i in range(len(frames)) if lo <= i / fps < hi):
            hits += 1
        else:
            missed.append(w["w"])
    return {"words": total, "with_open_frame": hits, "share": round(hits / total, 4) if total else None,
            "missed": missed, "min_len_s": min_len}


def phrases(words, max_gap=0.3):
    """Group words into phrases split at pauses longer than max_gap seconds. Returns [(start, end)]."""
    out = []
    for w in sorted(words, key=lambda w: w["start"]):
        if out and w["start"] - out[-1][1] <= max_gap:
            out[-1] = (out[-1][0], max(out[-1][1], w["end"]))
        else:
            out.append((w["start"], w["end"]))
    return out


def phrase_edges(frames, fps, spans, search=0.3):
    """Per phrase: first open frame minus phrase start, and last open frame end minus phrase end (seconds).

    Open frames are looked for up to `search` seconds outside the phrase, but never past halfway to the neighbouring
    phrase, so a short pause cannot hand one phrase's frames to the next."""
    spans = sorted(spans)
    rows = []
    for k, (a, b) in enumerate(spans):
        lo = max(a - search, (spans[k - 1][1] + a) / 2) if k else a - search
        hi = min(b + search, (b + spans[k + 1][0]) / 2) if k + 1 < len(spans) else b + search
        idx = [i for i in range(len(frames)) if lo <= i / fps < hi and is_open(frames[i])]
        if not idx:
            rows.append({"start": a, "end": b, "onset_err": None, "offset_err": None})
            continue
        rows.append({"start": round(a, 3), "end": round(b, 3), "onset_err": round(idx[0] / fps - a, 3),
                     "offset_err": round((idx[-1] + 1) / fps - b, 3)})
    return rows


def report(timeline, words=None, guard=0.1, gaps=None, runs=None):
    """Scores against whatever references are given: word timings, loudness runs, inserted silent gaps."""
    frames, fps = timeline["frames"], timeline["fps"]
    out = {}
    if words:
        spans = [(w["start"], w["end"]) for w in words]
        out.update({
            "by_words": open_share(frames, fps, spans, 0.0),
            "by_words_guarded": open_share(frames, fps, spans, guard),
            "words": words_with_open_frame(frames, fps, words, min_len=0.15),
            "phrases": phrase_edges(frames, fps, phrases(words)),
        })
    if runs:
        out["by_loudness"] = open_share(frames, fps, runs, 0.0)
        out["by_loudness_guarded"] = open_share(frames, fps, runs, guard)
        out["loudness_runs"] = phrase_edges(frames, fps, runs)
    if gaps:
        n = op = 0
        for a, b in gaps:
            for i, s in enumerate(frames):
                if a + guard <= i / fps < b - guard:
                    n += 1
                    op += is_open(s)
        out["inserted_gaps"] = {"guard_s": guard, "frames": n, "open": op, "open_share": round(op / n, 4) if n else None}
    return out
