"""Finding, fetching and running Rhubarb Lip Sync (MIT, https://github.com/DanielSWolf/rhubarb-lip-sync).

This repo does not ship the Rhubarb binary. `fetch()` downloads the official release zip from GitHub, checks its size
(and its SHA-256 where pinned), and unpacks it into a cache folder.
"""
import hashlib
import json
import os
import platform
import shutil
import stat
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path

VERSION = "1.14.0"
BASE_URL = f"https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v{VERSION}"
# Byte sizes from the GitHub release API. The macOS SHA-256 was computed from a fresh download of the release asset;
# GitHub's API returned no digest for these assets, so Linux and Windows are checked by size only.
RELEASES = {
    "macOS": {"size": 86870942, "sha256": "f991deacac6c973a14a4431a16a58b842f436531e120cfaea142c87c0d3ab4c5"},
    "Linux": {"size": 87225003, "sha256": None},
    "Windows": {"size": 87374842, "sha256": None},
}
CACHE = Path(os.environ.get("BLOCKY_LIPSYNC_CACHE", Path.home() / ".cache" / "blocky-lipsync"))
AUDIO_RHUBARB_READS = {".wav", ".ogg"}


class RhubarbError(RuntimeError):
    pass


def platform_name():
    return {"Darwin": "macOS", "Linux": "Linux", "Windows": "Windows"}.get(platform.system())


def _exe_name():
    return "rhubarb.exe" if platform.system() == "Windows" else "rhubarb"


def find(binary=None):
    """Path to a working rhubarb: the argument, $RHUBARB, PATH, then the fetch cache."""
    candidates = [binary, os.environ.get("RHUBARB"), shutil.which("rhubarb")]
    name = platform_name()
    if name:
        candidates.append(CACHE / f"Rhubarb-Lip-Sync-{VERSION}-{name}" / _exe_name())
    for c in candidates:
        if c and Path(c).is_file():
            return Path(c)
    raise RhubarbError("rhubarb not found. Run `blocky-lipsync fetch-rhubarb`, put rhubarb on PATH, "
                       "or set RHUBARB=/path/to/rhubarb.")


def version(binary):
    out = subprocess.run([str(binary), "--version"], capture_output=True, text=True, check=True).stdout
    return out.strip().split()[-1]


def _safe_extract(zf, dest):
    root = dest.resolve()
    for member in zf.infolist():
        target = (dest / member.filename).resolve()
        if root != target and root not in target.parents:
            raise RhubarbError(f"refusing to unpack {member.filename!r} outside {dest}")
    zf.extractall(dest)


def fetch(dest=None, quiet=False):
    """Download and unpack the official release for this platform. Returns the binary's path."""
    name = platform_name()
    if name not in RELEASES:
        raise RhubarbError(f"no Rhubarb release for {platform.system()}")
    dest = Path(dest or CACHE)
    exe = dest / f"Rhubarb-Lip-Sync-{VERSION}-{name}" / _exe_name()
    if exe.is_file():
        return exe
    dest.mkdir(parents=True, exist_ok=True)
    url = f"{BASE_URL}/Rhubarb-Lip-Sync-{VERSION}-{name}.zip"
    want = RELEASES[name]
    with tempfile.TemporaryDirectory() as tmp:
        zpath = Path(tmp) / "rhubarb.zip"
        if not quiet:
            print(f"downloading {url} ({want['size'] / 1e6:.0f} MB)")
        urllib.request.urlretrieve(url, zpath)
        size = zpath.stat().st_size
        if size != want["size"]:
            raise RhubarbError(f"download is {size} bytes, expected {want['size']}")
        digest = hashlib.sha256(zpath.read_bytes()).hexdigest()
        if want["sha256"] and digest != want["sha256"]:
            raise RhubarbError(f"SHA-256 {digest} does not match the pinned {want['sha256']}")
        with zipfile.ZipFile(zpath) as zf:
            _safe_extract(zf, dest)
    exe.chmod(exe.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    if not quiet:
        print(f"rhubarb {VERSION} -> {exe} (sha256 {digest})")
    return exe


def _to_wav(audio, tmp):
    """Rhubarb reads WAV and Ogg Vorbis. Anything else goes through ffmpeg to 16 kHz mono WAV."""
    if audio.suffix.lower() in AUDIO_RHUBARB_READS:
        return audio
    if not shutil.which("ffmpeg"):
        raise RhubarbError(f"{audio.suffix} needs ffmpeg to convert it; or pass a WAV file")
    out = Path(tmp) / "audio.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(audio), "-ac", "1", "-ar", "16000", str(out)], check=True)
    return out


def run(audio, transcript=None, recognizer="pocketSphinx", extended="GHX", binary=None):
    """Mouth cues for `audio`: (cues, info). cues is [{"start", "end", "value"}] in seconds, as Rhubarb writes them."""
    exe = find(binary)
    audio = Path(audio)
    with tempfile.TemporaryDirectory() as tmp:
        src = _to_wav(audio, tmp)
        out = Path(tmp) / "cues.json"
        cmd = [str(exe), "-q", "-f", "json", "--recognizer", recognizer, "--extendedShapes", extended, "-o", str(out)]
        if transcript:
            dialog = Path(tmp) / "dialog.txt"
            dialog.write_text(transcript)
            cmd += ["-d", str(dialog)]
        res = subprocess.run(cmd + [str(src)], capture_output=True, text=True)
        if res.returncode != 0:
            raise RhubarbError(f"rhubarb failed ({res.returncode}): {res.stderr.strip()[-400:]}")
        data = json.loads(out.read_text())
    info = {"version": version(exe), "recognizer": recognizer, "extended_shapes": extended,
            "transcript": bool(transcript), "duration": data["metadata"]["duration"]}
    return data["mouthCues"], info
