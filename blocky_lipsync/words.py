"""Word timings from mlx-whisper (Apple Silicon only, optional: `pip install mlx-whisper`).

With a transcript, the transcript's words are kept and each takes the time of the whisper word it lines up with
(difflib). Transcript words whisper did not hear are placed between their neighbours and counted as unmatched.
Output: {"words": [{"w", "start", "end"}], "model", "matched"} with times in seconds.
"""
import difflib
import re

# medium, not small: on the demo sample whisper-small ended phrases about 0.2 s early, while medium was within 0.11 s
# of the loudness edges apart from the first word, which it started at 0.00 s. The first use downloads 1.5 GB.
DEFAULT_MODEL = "mlx-community/whisper-medium-mlx"


def _key(s):
    return re.sub(r"[^a-z0-9']", "", s.lower())


def _whisper(audio, model, prompt):
    try:
        import mlx_whisper
    except ImportError as ex:
        raise RuntimeError("word timings need mlx-whisper (Apple Silicon): pip install mlx-whisper") from ex
    r = mlx_whisper.transcribe(str(audio), path_or_hf_repo=model, word_timestamps=True, language="en",
                               initial_prompt=prompt)
    return [{"w": w["word"].strip(), "start": float(w["start"]), "end": float(w["end"])}
            for s in r["segments"] for w in s.get("words", [])]


def match(script_words, heard):
    """Give each script word the time of the heard word it lines up with. Returns (words, matched_count)."""
    sm = difflib.SequenceMatcher(a=[_key(w) for w in script_words], b=[_key(h["w"]) for h in heard], autojunk=False)
    times = [None] * len(script_words)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                times[i1 + k] = (heard[j1 + k]["start"], heard[j1 + k]["end"])
    matched = sum(t is not None for t in times)
    for i, t in enumerate(times):
        if t is None:
            prev = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), prev + 0.3)
            times[i] = (prev, max(prev + 0.05, nxt))
    words = [{"w": w, "start": round(s, 3), "end": round(e, 3)} for w, (s, e) in zip(script_words, times)]
    return words, matched


def align(audio, transcript=None, model=DEFAULT_MODEL):
    heard = _whisper(audio, model, transcript[:800] if transcript else None)
    if not transcript:
        words = [{"w": h["w"], "start": round(h["start"], 3), "end": round(h["end"], 3)} for h in heard]
        return {"model": model, "matched": f"{len(words)}/{len(words)}", "words": words}
    script = transcript.split()
    words, matched = match(script, heard)
    return {"model": model, "matched": f"{matched}/{len(script)}", "words": words}
