"""Print where each phase stands. Only reads files.

    python -m voidh.status
"""
import json
from pathlib import Path

from .runner import DATA, ROOT, Trial, pid_alive, pilot_trials, read_json, read_lines

PREREG = ROOT / "prereg"


def _schedule(phase: str) -> list[Trial]:
    if phase == "pilot":
        return pilot_trials()
    entries = json.loads((PREREG / "schedule.json").read_text(encoding="utf-8"))
    return [Trial(e["trial"], {}, e["model"], e["condition"], e["seed"]) for e in entries]


def runner_active(data_dir: Path) -> bool:
    try:
        return pid_alive(int((data_dir / "runner.lock").read_text().strip()))
    except (OSError, ValueError):
        return False


def collect(data_dir: Path, schedules: dict[str, list[Trial]]) -> dict:
    active = runner_active(data_dir)
    out = {"phases": {}, "tokens": {}, "paused": None}
    for phase, trials in schedules.items():
        pdir = data_dir / phase
        row = dict(finished=0, running=0, incomplete=0, waiting=0)
        for t in trials:
            d = pdir / t.id
            if (d / "call3.json").exists():
                row["finished"] += 1
            elif (d / "incomplete.json").exists():
                row["incomplete"] += 1
            elif active and any(d.glob("call?.sent")):
                row["running"] += 1
            else:
                row["waiting"] += 1
            for f in d.glob("call?.json"):
                try:
                    usage = read_json(f).get("usage") or {}
                except (OSError, ValueError):
                    continue
                tin = sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                tot = out["tokens"].setdefault(t.model, [0, 0])
                tot[0] += tin
                tot[1] += usage.get("output_tokens") or 0
        row["failed"] = len(read_lines(pdir / "failures.jsonl"))
        row["lost"] = len(read_lines(pdir / "lost_answers.jsonl"))
        out["phases"][phase] = row
    paused = data_dir / "PAUSED.json"
    if paused.exists():
        out["paused"] = read_json(paused)
    return out


def render(info: dict) -> str:
    cols = ["finished", "running", "incomplete", "waiting", "failed", "lost"]
    lines = ["phase  " + " ".join(f"{c:>10}" for c in cols)]
    for phase, row in info["phases"].items():
        lines.append(f"{phase:<6} " + " ".join(f"{row[c]:>10}" for c in cols))
    lines += ["", "tokens (input includes cache)  input  output"]
    for model, (tin, tout) in sorted(info["tokens"].items()):
        lines.append(f"  {model:<28} {tin:>8} {tout:>7}")
    if not info["tokens"]:
        lines.append("  none yet")
    p = info["paused"]
    if p:
        lines.append(f"\nPAUSED at {p.get('time')} ({p.get('phase')} {p.get('trial')} {p.get('step')}): "
                     f"usage limit, resets {p.get('reset') or 'at an unknown time'}")
    return "\n".join(lines)


def main() -> None:
    print(render(collect(DATA, {"main": _schedule("main"), "pilot": _schedule("pilot")})))


if __name__ == "__main__":
    main()
