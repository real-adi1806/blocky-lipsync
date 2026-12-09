"""Run the Blender step headless and put the frames and the audio together with ffmpeg."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

FACE_SCRIPT = Path(__file__).resolve().parent / "blender_face.py"


def find_blender(blender=None):
    for c in (blender, os.environ.get("BLENDER"), shutil.which("blender"),
              "/Applications/Blender.app/Contents/MacOS/Blender"):
        if c and Path(c).is_file():
            return str(c)
    raise RuntimeError("Blender not found. Put `blender` on PATH or set BLENDER=/path/to/blender.")


def _blender(args, blender=None, tag="BLOCKY_FACE"):
    cmd = [find_blender(blender), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(FACE_SCRIPT), "--"]
    res = subprocess.run(cmd + args, capture_output=True, text=True)
    line = next((l for l in res.stdout.splitlines() if l.startswith(tag + " ")), None)
    if res.returncode != 0 or line is None:
        tail = (res.stdout + res.stderr).strip().splitlines()[-25:]
        raise RuntimeError("Blender step failed:\n" + "\n".join(tail))
    return json.loads(line[len(tag) + 1:])


def frames(timeline, out_dir, size=360, engine="workbench", blend=None, first=0, last=None, blink=True, blender=None):
    args = ["--timeline", str(timeline), "--out-dir", str(out_dir), "--size", str(size), "--engine", engine,
            "--first", str(first)]
    if last is not None:
        args += ["--last", str(last)]
    if blend:
        args += ["--blend", str(blend)]
    if not blink:
        args.append("--no-blink")
    return _blender(args, blender)


def sheet(out_png, size=900, engine="workbench", blender=None):
    return _blender(["--sheet", str(out_png), "--size", str(size), "--engine", engine], blender, tag="BLOCKY_SHEET")


def mux(frame_dir, fps, audio, out_mp4, start=0):
    """Frames f_0000.png... plus the audio into an H.264/AAC mp4."""
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-start_number", str(start),
           "-i", str(Path(frame_dir) / "f_%04d.png")]
    if audio:
        cmd += ["-ss", f"{start / fps:.4f}", "-i", str(audio), "-c:a", "aac", "-b:a", "128k", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(out_mp4)]
    subprocess.run(cmd, check=True)


def gif(frame_dir, fps, out_gif, width=240, start=0, gif_fps=15):
    vf = f"fps={gif_fps},scale={width}:-1:flags=neighbor,split[a][b];[a]palettegen=max_colors=48[p];[b][p]paletteuse"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-start_number", str(start),
                    "-i", str(Path(frame_dir) / "f_%04d.png"), "-vf", vf, "-loop", "0", str(out_gif)], check=True)


def clip(timeline, audio, out_mp4, size=360, engine="workbench", blend=None, gif_path=None, keep_frames=None,
         blender=None):
    """Render the whole timeline and write an mp4 with sound. Returns the Blender step's report."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found. Install it and put it on PATH.")
    tl = json.loads(Path(timeline).read_text())
    with tempfile.TemporaryDirectory() as tmp:
        frame_dir = Path(keep_frames) if keep_frames else Path(tmp)
        frame_dir.mkdir(parents=True, exist_ok=True)
        info = frames(timeline, frame_dir, size=size, engine=engine, blend=blend, blender=blender)
        mux(frame_dir, tl["fps"], audio, out_mp4)
        if gif_path:
            gif(frame_dir, tl["fps"], gif_path)
    return info
