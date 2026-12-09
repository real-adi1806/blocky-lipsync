"""Does the description load the skill for the right requests and not the wrong ones?

For each query in triggers.json: a fresh folder with the skill at .claude/skills/blocky-lipsync/, the
tool's README and one audio file, one `claude -p` session, and a check of whether the model called
the Skill tool for blocky-lipsync. Same clean room as run_evals.py.

  BL_VENV=... python3 trigger_check.py [--models claude-haiku-5-5] [--runs 1]
Writes triggers-LABEL.json and prints one line per query. Real model calls on your own account.
"""
import argparse, json, os, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_evals as R

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "triggers.json").read_text())


def run_one(job):
    q, model, k = job
    sbx = R.SCRATCH / "trig" / f"{q['id']}-{model}-{k}"
    if sbx.exists():
        shutil.rmtree(sbx)
    sbx.mkdir(parents=True)
    for name, src in SPEC["files"].items():
        shutil.copy(HERE / "fixtures" / src, sbx / name)
    d = sbx / ".claude" / "skills" / "blocky-lipsync"
    d.parent.mkdir(parents=True)
    shutil.copytree(R.SKILL_DIR, d, ignore=shutil.ignore_patterns("dev", ".*"))
    env = {k_: v for k_, v in os.environ.items() if k_ not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
    env["PATH"] = f"{R.VENV / 'bin'}:{env['PATH']}"
    cmd = ["claude", "-p", q["prompt"], "--model", model, "--setting-sources", "project", "--strict-mcp-config",
           "--no-session-persistence", "--permission-mode", "bypassPermissions",
           "--max-budget-usd", "0.5", "--output-format", "stream-json", "--verbose"]
    try:
        out = subprocess.run(cmd, cwd=sbx, env=env, capture_output=True, text=True, timeout=300).stdout
    except subprocess.TimeoutExpired as e:
        out = (e.stdout.decode() if isinstance(e.stdout, bytes) else e.stdout) or ""
    fired, cost = False, None
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            cost = ev.get("total_cost_usd")
        for c in ((ev.get("message") or {}).get("content") or []):
            if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "Skill" \
                    and "blocky-lipsync" in str(c.get("input", {}).get("skill", "")):
                fired = True
    return {"id": q["id"], "model": model, "run": k, "should_trigger": q["should_trigger"], "triggered": fired,
            "correct": fired == q["should_trigger"], "cost_usd": cost}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["claude-haiku-5-5"])
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--label", default="haiku")
    a = ap.parse_args()
    jobs = [(q, m, k) for q in SPEC["queries"] for m in a.models for k in range(1, a.runs + 1)]
    with ThreadPoolExecutor(a.jobs) as ex:
        results = list(ex.map(run_one, jobs))
    (HERE / f"triggers-{a.label}.json").write_text(json.dumps(results, indent=1))
    for r in results:
        print(f"{'ok  ' if r['correct'] else 'MISS'} {r['id']:<4} {r['model']:<18} should={r['should_trigger']!s:<5} triggered={r['triggered']}")
    print(f"{sum(r['correct'] for r in results)}/{len(results)} as intended")


if __name__ == "__main__":
    main()
