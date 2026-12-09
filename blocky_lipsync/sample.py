"""A speech sample with known pauses, made on this machine with macOS `say`.

Each phrase is spoken to its own file, then the files are joined with silence of a set length between them, so the
pauses are known exactly (the voice's own padding inside each phrase only makes the real silence longer).

macOS licence note: the system voices may be used for personal, non-commercial projects and may not be published or
redistributed (macOS Software License Agreement, section 2.F). Keep the generated audio on your machine.
"""
import json
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

RATE = 22050
PHRASES = (
    "Good morning, and welcome to the workshop.",
    "Today we will build a small robot from paper and glue.",
    "Please keep your hands away from the hot plate.",
    "Thank you, see you next week.",
)


def _say(text, out, voice=None):
    cmd = ["say", "-o", str(out), "--file-format=WAVE", f"--data-format=LEI16@{RATE}"]
    if voice:
        cmd += ["-v", voice]
    subprocess.run(cmd + [text], check=True)


def make(out_wav, phrases=PHRASES, voice=None, gap=0.8, lead=0.5, tail=0.6):
    """Write the sample and return its plan: phrase spans and the inserted silent gaps, in seconds."""
    if not shutil.which("say"):
        raise RuntimeError("`say` is macOS only. Use `timeline` and `render` with your own WAV recording instead.")
    out_wav = Path(out_wav)
    pcm, t, plan = bytearray(), 0.0, {"rate": RATE, "voice": voice, "phrases": [], "gaps": []}

    def silence(sec):
        nonlocal t
        n = int(round(sec * RATE))
        pcm.extend(b"\x00\x00" * n)
        plan["gaps"].append([round(t, 4), round(t + n / RATE, 4)])
        t += n / RATE

    with tempfile.TemporaryDirectory() as tmp:
        silence(lead)
        for k, text in enumerate(phrases):
            p = Path(tmp) / f"p{k}.wav"
            _say(text, p, voice)
            with wave.open(str(p)) as w:
                if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, RATE):
                    raise RuntimeError(f"unexpected say output format in {p}")
                data = w.readframes(w.getnframes())
            plan["phrases"].append({"text": text, "start": round(t, 4), "end": round(t + len(data) / 2 / RATE, 4)})
            pcm.extend(data)
            t += len(data) / 2 / RATE
            silence(gap if k < len(phrases) - 1 else tail)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(pcm))
    plan["duration"] = round(t, 4)
    return plan


def transcript(plan):
    return " ".join(p["text"] for p in plan["phrases"])


def save_plan(plan, path):
    Path(path).write_text(json.dumps(plan, indent=1) + "\n")
