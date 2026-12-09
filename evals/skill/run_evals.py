"""Run the three eval tasks clean-room with `claude -p`, with and without the skill.

Clean room: a fresh folder per run, no CLAUDE.md, no user settings or skills (--setting-sources
project), no MCP servers. Both arms get the same files (the tool's README, the audio), the same
PATH (the tool installed in a venv, Blender, ffmpeg) and the same prompt. The only difference is
that the "with" arm has skills/blocky-lipsync copied to .claude/skills/blocky-lipsync/.

  BL_VENV=/path/to/venv BL_SCRATCH=/path/to/scratch BLOCKY_LIPSYNC_CACHE=/path/to/rhubarb-cache \
  python3 run_evals.py --models claude-haiku-5-5 --runs 2 [--tasks t01] [--arms with without] [--label NAME]

Each run is a real `claude -p` session on your own account. Writes runs-LABEL/<task>/<model>/<arm>/runN/
(final.txt, meta.json, commands.txt; transcript.jsonl is gitignored). Grade with grade.py.
"""
import argparse, json, os, shutil, subprocess, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SKILL_DIR = REPO / "skills" / "blocky-lipsync"
VENV = Path(os.environ["BL_VENV"])
SCRATCH = Path(os.environ.get("BL_SCRATCH") or Path(tempfile.gettempdir()) / "blocky-lipsync-evals")
TIMEOUT = 900


def run_one(job):
    task, model, arm, k, preamble, runs_dir = job
    out = runs_dir / task["id"] / model / arm / f"run{k}"
    if (out / "final.txt").exists():
        return f"skip {out}"
    out.mkdir(parents=True, exist_ok=True)
    sbx = SCRATCH / "sbx" / runs_dir.name / f"{task['id']}-{model}-{arm}-{k}"
    if sbx.exists():
        shutil.rmtree(sbx)
    sbx.mkdir(parents=True)
    for name in ["README.md", *task["fixtures"]]:
        shutil.copy(HERE / "fixtures" / name, sbx / name)
    if arm == "with":
        d = sbx / ".claude" / "skills" / "blocky-lipsync"
        d.parent.mkdir(parents=True)
        shutil.copytree(SKILL_DIR, d, ignore=shutil.ignore_patterns("dev", ".*"))
    env = {k_: v for k_, v in os.environ.items() if k_ not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
    env["PATH"] = f"{VENV / 'bin'}:{env['PATH']}"
    cmd = ["claude", "-p", preamble + "\n\n" + task["prompt"], "--model", model, "--setting-sources", "project",
           "--strict-mcp-config", "--no-session-persistence", "--permission-mode", "bypassPermissions",
           "--max-budget-usd", "2", "--output-format", "stream-json", "--verbose"]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=sbx, env=env, capture_output=True, text=True, timeout=TIMEOUT)
        stdout, stderr, rc = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        stdout = (e.stdout.decode() if isinstance(e.stdout, bytes) else e.stdout) or ""
        stderr, rc = "TIMEOUT", -9
    (out / "transcript.jsonl").write_text(stdout)
    final, cost, failed, cmds, skills = "", None, False, [], []
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            final, cost, failed = ev.get("result") or "", ev.get("total_cost_usd"), bool(ev.get("is_error"))
        for c in ((ev.get("message") or {}).get("content") or []):
            if isinstance(c, dict) and c.get("type") == "tool_use":
                if c.get("name") == "Bash":
                    cmds.append(c["input"].get("command", ""))
                if c.get("name") == "Skill":
                    skills.append(str(c["input"].get("skill", "")))
    (out / "commands.txt").write_text("\n---\n".join(cmds))
    if rc != 0 or failed:  # an errored session is not an answer: do not save it, so it is not graded
        note, final = (final or stderr)[-300:], ""
    else:
        note = ""
    meta = {"task": task["id"], "model": model, "arm": arm, "run": k, "seconds": round(time.time() - t0, 1),
            "returncode": rc, "cost_usd": cost, "skill_calls": skills, "sandbox": str(sbx), "error": note}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    if final:
        (out / "final.txt").write_text(final)
    return f"done {task['id']} {model} {arm} run{k} rc={rc} {meta['seconds']}s cost={cost} skill_calls={skills} final={'yes' if final else 'NO'}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["claude-haiku-5-5"])
    ap.add_argument("--arms", nargs="+", default=["with", "without"])
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--first-run", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--tasks", nargs="*", default=None)
    ap.add_argument("--label", default="main")
    a = ap.parse_args()
    runs_dir = HERE / f"runs-{a.label}"
    spec = json.loads((HERE / "evals.json").read_text())
    tasks = [t for t in spec["tasks"] if not a.tasks or any(t["id"].startswith(p) for p in a.tasks)]
    jobs = [(t, m, arm, k, spec["preamble"], runs_dir) for k in range(a.first_run, a.first_run + a.runs)
            for t in tasks for m in a.models for arm in a.arms]
    print(f"{len(jobs)} sessions, {a.jobs} at a time", flush=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        for msg in ex.map(run_one, jobs):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
