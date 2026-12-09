# Setup

Needs Python 3.10 or later, `ffmpeg` and Blender (on `PATH`, or set `BLENDER=/path/to/blender`).

## Install the tool

From a clone of the repository, inside a virtual environment:

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install .
```

The core has no Python dependencies. Once the repository is public, this also works:
`pip install git+https://github.com/real-adi1806/blocky-lipsync`.

## Rhubarb

```bash
blocky-lipsync fetch-rhubarb
```

This downloads the official Rhubarb Lip Sync 1.14.0 release (about 87 MB) into a cache
folder (`~/.cache/blocky-lipsync`, or the folder in `BLOCKY_LIPSYNC_CACHE`). The size is checked,
and on macOS a SHA-256 too. `timeline` finds it by itself afterwards. If it cannot, pass
`--rhubarb /path/to/rhubarb`.

## Word timings (optional)

`blocky-lipsync words` needs the `[words]` extra (`mlx-whisper`, Apple Silicon only). The
extra pulls in torch and downloads a 1.5 GB model on first use. `timeline --words` only
reads the JSON file that `words` writes. Most requests do not need it. Do not install it
unless asked for word gating.

## The demo

`blocky-lipsync demo -o blocky-demo --voice Daniel` makes a speech sample with macOS `say`,
so it only works on a Mac, and the sample is for personal use (Apple's licence). Add
`--no-words` to skip whisper. For a user's own recording, use `timeline` and `render`
instead.

## Mouth sheet

`blocky-lipsync sheet -o shapes.png` renders all nine mouth shapes on one picture. `-o` is
required.
