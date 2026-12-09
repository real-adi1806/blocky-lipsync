"""blocky-lipsync: speech audio in, mouth-shape timeline out, and a blocky Blender face that says it."""
import argparse
import json
import sys
import time
from pathlib import Path

from . import measure, render, rhubarb, sample, timeline


def _read_transcript(path):
    return Path(path).read_text().strip() if path else None


def cmd_fetch(a):
    print(rhubarb.fetch(a.dest))


def cmd_timeline(a):
    cues, info = rhubarb.run(a.audio, _read_transcript(a.transcript), recognizer=a.recognizer, binary=a.rhubarb)
    spans = None
    if a.words:
        spans = [(w["start"], w["end"]) for w in json.loads(Path(a.words).read_text())["words"]]
    tl = timeline.build(cues, info, fps=a.fps, audio_name=Path(a.audio).name, spans=spans, pad=a.gate_pad)
    problems = timeline.check(tl)
    timeline.save(tl, a.out)
    print(f"{a.out}: {len(tl['cues'])} cues, {tl['frame_count']} frames at {a.fps} fps"
          + (f", PROBLEMS: {problems}" if problems else ""))
    return 1 if problems else 0


def cmd_words(a):
    from . import words
    res = words.align(a.audio, _read_transcript(a.transcript), model=a.model or words.DEFAULT_MODEL)
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    print(f"{a.out}: {len(res['words'])} words, matched {res['matched']}")


def cmd_check(a):
    problems = timeline.check(timeline.load(a.timeline))
    print("ok" if not problems else "\n".join(problems))
    return 1 if problems else 0


def cmd_measure(a):
    words = json.loads(Path(a.words).read_text())["words"] if a.words else None
    gaps = json.loads(Path(a.plan).read_text())["gaps"] if a.plan else None
    runs = measure.speech_runs(a.audio) if a.audio else None
    if not (words or gaps or runs):
        raise RuntimeError("give --words, --audio or --plan to measure against")
    print(json.dumps(measure.report(timeline.load(a.timeline), words, guard=a.guard, gaps=gaps, runs=runs), indent=1))


def cmd_render(a):
    info = render.clip(a.timeline, a.audio, a.out, size=a.size, engine=a.engine, blend=a.blend, gif_path=a.gif)
    print(f"{a.out}: {json.dumps(info)}")
    return 1 if info["mismatched_frames"] else 0


def cmd_sheet(a):
    print(json.dumps(render.sheet(a.out, size=a.size, engine=a.engine)))


def cmd_demo(a):
    """Make a speech sample, its timeline and a clip with sound, all in one folder."""
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    wav = out / "speech.wav"
    plan = sample.make(wav, voice=a.voice)
    sample.save_plan(plan, out / "speech.plan.json")
    text = sample.transcript(plan)
    (out / "transcript.txt").write_text(text + "\n")
    cues, info = rhubarb.run(wav, text, binary=a.rhubarb)
    tl = timeline.build(cues, info, fps=a.fps, audio_name=wav.name)
    timeline.save(tl, out / "timeline.json")
    problems = timeline.check(tl)
    print(f"timeline: {len(tl['cues'])} cues, {tl['frame_count']} frames, check {'ok' if not problems else problems}")
    w = None
    if not a.no_words:
        from . import words
        w = words.align(wav, text)
        (out / "words.json").write_text(json.dumps(w, indent=1) + "\n")
    m = measure.report(tl, w["words"] if w else None, gaps=plan["gaps"], runs=measure.speech_runs(wav))
    (out / "measure.json").write_text(json.dumps(m, indent=1) + "\n")
    lo = m["by_loudness"]
    print(f"open share (loudness reference): speech {lo['speech_open_share']}, silence {lo['silence_open_share']};"
          f" inside inserted gaps {m['inserted_gaps']['open_share']}")
    info = render.clip(out / "timeline.json", wav, out / "clip.mp4", size=a.size, engine=a.engine,
                       gif_path=out / "clip.gif")
    print(f"clip: {out / 'clip.mp4'} {json.dumps(info)} in {time.time() - t0:.1f} s")
    return 1 if problems or info["mismatched_frames"] else 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="blocky-lipsync", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("fetch-rhubarb", help="download the official Rhubarb release into the cache")
    s.add_argument("--dest")
    s.set_defaults(fn=cmd_fetch)

    s = sub.add_parser("timeline", help="audio (and optional transcript) to a mouth-shape timeline JSON")
    s.add_argument("audio")
    s.add_argument("-t", "--transcript", help="text file with what is said; helps Rhubarb pick shapes")
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--fps", type=int, default=30)
    s.add_argument("--recognizer", choices=("pocketSphinx", "phonetic"), default="pocketSphinx",
                   help="pocketSphinx for English, phonetic for other languages")
    s.add_argument("--words", help="words JSON; force the rest shape outside the words")
    s.add_argument("--gate-pad", type=float, default=0.1, help="seconds kept around each word when gating")
    s.add_argument("--rhubarb", help="path to the rhubarb binary")
    s.set_defaults(fn=cmd_timeline)

    s = sub.add_parser("words", help="word timings with mlx-whisper (Apple Silicon)")
    s.add_argument("audio")
    s.add_argument("-t", "--transcript")
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--model", default=None, help="mlx-whisper model (default: whisper-medium-mlx)")
    s.set_defaults(fn=cmd_words)

    s = sub.add_parser("check", help="validate a timeline file")
    s.add_argument("timeline")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("measure", help="open-mouth share in speech and in silence")
    s.add_argument("timeline")
    s.add_argument("--words", help="words JSON from `blocky-lipsync words`")
    s.add_argument("--audio", help="16-bit WAV; loud stretches count as speech (clean audio only)")
    s.add_argument("--plan", help="speech.plan.json from the demo, to score the inserted silent gaps")
    s.add_argument("--guard", type=float, default=0.1)
    s.set_defaults(fn=cmd_measure)

    for name, fn, hlp in (("render", cmd_render, "render the face saying a timeline, mp4 with sound"),
                          ("demo", cmd_demo, "one command: make a speech sample with macOS say, then the clip")):
        s = sub.add_parser(name, help=hlp)
        if name == "render":
            s.add_argument("timeline")
            s.add_argument("audio")
            s.add_argument("-o", "--out", required=True)
            s.add_argument("--gif")
            s.add_argument("--blend", help="also save the keyed scene as a .blend")
        else:
            s.add_argument("-o", "--out", default="blocky-demo")
            s.add_argument("--voice", help="a `say -v` voice name")
            s.add_argument("--fps", type=int, default=30)
            s.add_argument("--no-words", action="store_true", help="skip whisper (the loudness measurement still runs)")
            s.add_argument("--rhubarb")
        s.add_argument("--size", type=int, default=360)
        s.add_argument("--engine", choices=("workbench", "eevee"), default="workbench")
        s.set_defaults(fn=fn)

    s = sub.add_parser("sheet", help="render every mouth shape on one picture")
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--size", type=int, default=900)
    s.add_argument("--engine", choices=("workbench", "eevee"), default="workbench")
    s.set_defaults(fn=cmd_sheet)

    a = p.parse_args(argv)
    try:
        return a.fn(a) or 0
    except (rhubarb.RhubarbError, RuntimeError) as ex:
        print(f"error: {ex}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
