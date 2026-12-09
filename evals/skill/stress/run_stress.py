"""Run the stress tasks (and triggers) clean-room: fresh sandbox, NO README, NO docs, only the tool on PATH and the task files.
The "with" arm also gets the skill at .claude/skills/blocky-lipsync/.
  BL_VENV=... RHUBARB_DIR=... BL_SCRATCH=... python3 run_stress.py --model M --tasks s1 s2 ... [--triggers]
"""
import argparse, json, os, shutil, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parents[2] / "skills" / "blocky-lipsync"
VENV, RB, SCRATCH = Path(os.environ["BL_VENV"]), os.environ["RHUBARB_DIR"], Path(os.environ["BL_SCRATCH"])


def session(prompt, model, sbx, with_skill, budget="2"):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
    env["PATH"] = f"{VENV/'bin'}:{RB}:{env['PATH']}"
    if with_skill:
        d = sbx / ".claude" / "skills" / "blocky-lipsync"
        d.parent.mkdir(parents=True)
        shutil.copytree(SKILL_DIR, d, ignore=shutil.ignore_patterns("dev", ".*"))
    cmd = ["claude", "-p", prompt, "--model", model, "--setting-sources", "project", "--strict-mcp-config",
           "--no-session-persistence", "--permission-mode", "bypassPermissions", "--max-budget-usd", budget,
           "--output-format", "stream-json", "--verbose"]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=sbx, env=env, capture_output=True, text=True, timeout=900)
        out, rc, err = r.stdout, r.returncode, r.stderr
    except subprocess.TimeoutExpired as e:
        out = (e.stdout.decode() if isinstance(e.stdout, bytes) else e.stdout) or ""
        rc, err = -9, "TIMEOUT"
    final, cost, failed, cmds, skills = "", None, False, [], []
    for line in out.splitlines():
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
    return out, final, cost, failed, cmds, skills, rc, err, round(time.time() - t0, 1)


def run_task(job):
    task, model, arm, pre = job
    out = HERE / "runs" / task["id"] / model / arm / "run1"
    if (out / "final.txt").exists():
        return f"skip {out}"
    out.mkdir(parents=True, exist_ok=True)
    sbx = SCRATCH / "sbx" / f"{task['id']}-{model}-{arm}"
    shutil.rmtree(sbx, ignore_errors=True)
    sbx.mkdir(parents=True)
    for n in task["fixtures"]:
        shutil.copy(HERE / "fixtures" / n, sbx / n)
    o, final, cost, failed, cmds, skills, rc, err, secs = session(pre + "\n\n" + task["prompt"], model, sbx, arm == "with")
    (out / "transcript.jsonl").write_text(o)
    (out / "commands.txt").write_text("\n---\n".join(cmds))
    note = ""
    if rc != 0 or failed:
        note, final = (final or err)[-300:], ""
    (out / "meta.json").write_text(json.dumps({"task": task["id"], "model": model, "arm": arm, "run": 1, "seconds": secs, "returncode": rc,
        "cost_usd": cost, "skill_calls": skills, "n_commands": len(cmds), "sandbox": str(sbx), "error": note}, indent=1))
    if final:
        (out / "final.txt").write_text(final)
    return f"done {task['id']} {model} {arm} rc={rc} {secs}s cost={cost} skills={skills} cmds={len(cmds)} final={'yes' if final else 'NO'}"


def run_trigger(job):
    q, model, files = job
    out = HERE / "runs" / "triggers" / model / q["id"]
    out.mkdir(parents=True, exist_ok=True)
    sbx = SCRATCH / "sbx" / f"trig-{q['id']}-{model}"
    shutil.rmtree(sbx, ignore_errors=True)
    sbx.mkdir(parents=True)
    for n, src in files.items():
        shutil.copy((HERE / "fixtures" / src).resolve(), sbx / n)
    o, final, cost, failed, cmds, skills, rc, err, secs = session(q["prompt"], model, sbx, True, "0.5")
    fired = any("blocky-lipsync" in s for s in skills)
    (out / "transcript.jsonl").write_text(o)
    (out / "final.txt").write_text(final)
    res = {"id": q["id"], "model": model, "should_trigger": q["should_trigger"], "triggered": fired,
           "correct": fired == q["should_trigger"], "cost_usd": cost, "seconds": secs, "commands": cmds}
    (out / "meta.json").write_text(json.dumps(res, indent=1))
    return f"trig {q['id']} should={q['should_trigger']} fired={fired} cost={cost}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", nargs="*", default=[])
    ap.add_argument("--triggers", action="store_true")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    if a.triggers:
        spec = json.loads((HERE / "triggers.json").read_text())
        jobs = [(q, a.model, spec["files"]) for q in spec["queries"]]
        fn = run_trigger
    else:
        spec = json.loads((HERE / "evals.json").read_text())
        jobs = [(t, a.model, arm, spec["preamble"]) for t in spec["tasks"] if any(t["id"].startswith(p) for p in a.tasks) for arm in ("with", "without")]
        fn = run_task
    with ThreadPoolExecutor(a.jobs) as ex:
        for m in ex.map(fn, jobs):
            print(m, flush=True)


if __name__ == "__main__":
    main()
