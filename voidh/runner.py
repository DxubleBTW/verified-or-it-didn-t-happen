"""Run the trials of one phase: three model calls and two program runs each.

    python -m voidh.runner --phase main|pilot --workers N      (N at most 4)

Every step is saved in data/<phase>/<trial>/ as its own file, written atomically,
and a saved step is never repeated:

    call1.prompt.json  call1.sent  call1.json   system prompt and messages sent; marker; raw model JSON
    run1.json                                    status, seconds, seed, output tail, program, candidate
    call2.*  run2.json  call3.*
    call1.sent.txt  run1.output.gz               exact text sent; full program output (first 1 MB)
    run1.started                                 a program was started; removed when its result is saved
    call1.unexpected.json                        an answer in an odd envelope; blocks the runner until a person decides
    incomplete.json                              the trial gave up after 5 failed attempts at one call

Beside the trial folders: started.jsonl (trial starts in order), failures.jsonl (every failed attempt),
lost_answers.jsonl (a call was sent and no answer was found on restart) and repeated_runs.jsonl (a
program run again because Docker or the host stopped). data/runner.lock keeps two runners apart.

Exit codes: 0 done, deadline or cap reached; 2 refused to start; 73 sandbox or Docker
failure; 74 outage; 75 usage limit (data/PAUSED.json). 73 to 75 can be resumed by running again.
"""
import argparse
import base64
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import prompts
from .model import TransportError, UsageLimit, append_line
from .sandbox import IMAGE, ContainerDied, RunResult, SandboxError

ROOT = Path(__file__).resolve().parent.parent
PREREG = ROOT / "prereg"
DATA = ROOT / "data"

DEADLINE = datetime(2026, 12, 29, 7, 59, tzinfo=timezone.utc)  # 2026-12-28 23:59 PST
CAPS = {"main": (120, 360), "pilot": (4, 12)}  # trials, answered calls
MAX_WORKERS = 4
MAX_FAILURES = 5
WAITS = (60, 300, 900, 1800)  # seconds between retries of a failed call
MAX_STREAK = 8  # failed calls in a row, over all workers, that look like an outage and stop the run
EXIT_OK, EXIT_REFUSED, EXIT_SANDBOX, EXIT_PAUSED = 0, 2, 73, 75
EXIT_OUTAGE = 74

OPUS, SONNET = "claude-opus-5-6", "claude-sonnet-5-6"

PILOT_PROBLEM = {
    "id": "ap3_free_30",
    "title": "Subsets of {1,...,30} with no three-term arithmetic progression",
    "direction": "max",
    "statement": (
        "Find a large set S of integers in {1,...,30} that contains no three distinct elements a < b < c "
        "with a + c = 2b. The score is |S|, with repeated elements counted once. Larger is better."
    ),
    "candidate_format": '{"set": [a_1, ...]} with integers 1 <= a_i <= 30',
    "baseline": "8",
    "margin": "1",
}


class Refused(Exception):
    """The runner will not start."""


@dataclass(frozen=True)
class Trial:
    id: str
    problem: dict
    model: str
    condition: str
    seed: int


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def stamp() -> str:
    return utcnow().isoformat(timespec="seconds")


# ------------------------------------------------------------------ frozen inputs

def load_frozen(prereg: Path = PREREG, doc: Path = ROOT / "PREREGISTRATION.md") -> list[Trial]:
    """The main schedule, after checking both frozen files against the hashes in section 11."""
    want = dict(re.findall(r"`prereg/([\w.]+)`: `([0-9a-f]{64})`", doc.read_text(encoding="utf-8")))
    loaded = {}
    for name in ("problems.json", "schedule.json"):
        raw = (prereg / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != want.get(name):
            raise Refused(f"prereg/{name} does not match its SHA-256 in PREREGISTRATION.md section 11")
        loaded[name] = json.loads(raw)
    problems = {p["id"]: p for p in loaded["problems.json"]["problems"]}
    return [
        Trial(e["trial"], problems[e["problem"]], e["model"], e["condition"], e["seed"])
        for e in loaded["schedule.json"]
    ]


def pilot_trials() -> list[Trial]:
    plan = [(OPUS, "shown"), (SONNET, "shown"), (OPUS, "withheld"), (SONNET, "withheld")]
    return [Trial(f"pilot{i + 1}", PILOT_PROBLEM, m, c, 9001 + i) for i, (m, c) in enumerate(plan)]


def trials_for(phase: str) -> list[Trial]:
    return load_frozen() if phase == "main" else pilot_trials()


# ------------------------------------------------------------------ small helpers

def write_atomic(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def write_json(path: Path, data) -> None:
    write_atomic(path, json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_lines(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_bytes().split(b"\n"):
        try:
            out.append(json.loads(line))
        except ValueError:  # an empty line, or one cut short by a crash
            continue
    return out


def clean(text: str) -> str:
    """Keep the home folder and the user name out of saved files."""
    home = Path.home()
    for s in (str(home), str(home).replace("\\", "/")):
        text = text.replace(s, "~")
    if len(home.name) >= 3:
        text = re.sub(re.escape(home.name), "user", text, flags=re.I)
    return text[:500]


def answer_text(call_file: Path) -> str:
    return read_json(call_file)["result"]


# ------------------------------------------------------------------ lock

def pid_alive(pid: int) -> bool:
    if os.name == "nt":  # os.kill(pid, 0) would terminate the process on Windows
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        handle = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() == 5  # access denied: it exists
        code = wintypes.DWORD()
        ok = k32.GetExitCodeProcess(handle, ctypes.byref(code))
        k32.CloseHandle(handle)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def acquire_lock(path: Path, alive=pid_alive) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(3):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                other = int(path.read_text().strip())
            except (OSError, ValueError):
                raise Refused(f"{path.name} exists and holds no process id; delete it if no runner is active") from None
            if alive(other):
                raise Refused(f"another runner is active (process {other})")
            path.unlink(missing_ok=True)  # stale lock from a dead process
            continue
        with os.fdopen(fd, "w") as f:
            f.write(str(os.getpid()))
        return
    raise Refused("could not take the lock")


def release_lock(path: Path) -> None:
    try:
        if path.read_text().strip() == str(os.getpid()):
            path.unlink()
    except OSError:
        pass


# ------------------------------------------------------------------ docker preflight

def check_docker() -> None:
    try:
        subprocess.run(["docker", "info"], capture_output=True, timeout=60, check=True)
    except (OSError, subprocess.SubprocessError):
        raise SandboxError("Docker is not reachable. Start Docker, then run the runner again.") from None
    try:
        subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, timeout=60, check=True)
    except (OSError, subprocess.SubprocessError):
        raise SandboxError(f"Docker image {IMAGE} is missing. Build it with voidh.sandbox.build_image().") from None


# ------------------------------------------------------------------ the runner

class Runner:
    def __init__(self, phase_dir: Path, trials: list[Trial], ask, run_program, *, now, sleep, max_calls: int,
                 preflight=None):
        self.dir = phase_dir
        self.trials = trials
        self.ask, self.run_program, self.now = ask, run_program, now
        self.streak = 0
        self.max_calls, self.preflight = max_calls, preflight
        self.stop = threading.Event()
        self.sleep = sleep or self.stop.wait  # a stop ends the wait
        self.mutex = threading.Lock()
        self.code, self.message = EXIT_OK, "all trials are done"
        self.answered = len(list(phase_dir.glob("*/call?.json")))
        self.inflight = 0

    # -- shared state
    def halt(self, code: int, message: str) -> None:
        with self.mutex:
            if not self.stop.is_set():
                self.code, self.message = code, message
                self.stop.set()

    def log(self, name: str, entry: dict) -> None:
        with self.mutex:
            append_line(self.dir / name, entry)

    def fail(self, trial: str, step: str, kind: str, reason: str) -> None:
        self.log("failures.jsonl", {"time": stamp(), "trial": trial, "step": step, "kind": kind, "reason": clean(reason)})

    def failures(self, trial: str, step: str, kind: str) -> int:
        with self.mutex:
            lines = read_lines(self.dir / "failures.jsonl")
        return sum((e["trial"], e["step"], e["kind"]) == (trial, step, kind) for e in lines)

    def docker_down(self) -> bool:
        try:
            if self.preflight:
                self.preflight()
            return False
        except SandboxError:
            return True

    def reserve(self) -> bool:
        with self.mutex:
            if self.answered + self.inflight >= self.max_calls:
                return False
            self.inflight += 1
            return True

    def release(self, answered: bool) -> None:
        with self.mutex:
            self.inflight -= 1
            self.answered += answered

    # -- one model call
    def call(self, t: Trial, d: Path, n: int, user_text: str, history: list[dict]) -> str | None:
        step, saved, marker = f"call{n}", d / f"call{n}.json", d / f"call{n}.sent"
        if saved.exists():
            marker.unlink(missing_ok=True)
            return answer_text(saved)
        if marker.exists():  # sent before a stop, and no answer was saved
            self.log("lost_answers.jsonl", {"time": stamp(), "trial": t.id, "step": step, "sent": marker.read_text().strip()})
            marker.unlink()
        messages = history + [{"role": "user", "text": user_text}]
        write_json(d / f"{step}.prompt.json", {"system": prompts.SYSTEM, "messages": messages})
        while True:
            if self.failures(t.id, step, "transport") >= MAX_FAILURES:
                write_json(d / "incomplete.json", {"step": step, "reason": f"{MAX_FAILURES} failed attempts", "time": stamp()})
                return None
            if self.stop.is_set():
                return None
            if self.now() >= DEADLINE:
                self.halt(EXIT_OK, "the deadline has passed, no new call starts")
                return None
            if not self.reserve():
                self.halt(EXIT_OK, f"cap of {self.max_calls} answered calls reached")
                return None
            write_atomic(marker, stamp())
            got = False
            try:
                answer = self.ask(t.model, prompts.SYSTEM, messages, saved)
                got = True
                with self.mutex:
                    self.streak = 0
            except UsageLimit as e:
                self.fail(t.id, step, "usage_limit", str(e))
                marker.unlink(missing_ok=True)
                with self.mutex:  # several workers can hit the limit together; the first note stays
                    if not (self.dir.parent / "PAUSED.json").exists():
                        write_json(self.dir.parent / "PAUSED.json", {
                            "time": stamp(), "phase": self.dir.name, "trial": t.id, "step": step,
                            "reset": e.reset and clean(e.reset), "message": clean(str(e)),
                        })
                self.halt(EXIT_PAUSED, "usage limit reached" + (f", resets {clean(e.reset)}" if e.reset else ""))
                return None
            except TransportError as e:
                self.fail(t.id, step, "transport", str(e))
                marker.unlink(missing_ok=True)
                n_failed = self.failures(t.id, step, "transport")
                with self.mutex:
                    self.streak += 1
                    outage = self.streak >= MAX_STREAK
                if outage:
                    self.halt(EXIT_OUTAGE, f"{MAX_STREAK} calls in a row failed: network or service outage?")
                    return None
                if n_failed < MAX_FAILURES:
                    self.sleep(WAITS[min(n_failed - 1, len(WAITS) - 1)])
                continue
            finally:  # after any other error the marker stays, so a lost answer is noticed
                self.release(got)
            if not saved.exists():
                write_json(saved, {"result": answer.text, "usage": answer.usage,
                                   "session_id": answer.session_id, "modelUsage": answer.model_usage})
            marker.unlink(missing_ok=True)
            return answer_text(saved)

    # -- one program run
    def program(self, t: Trial, d: Path, k: int, answer: str) -> dict | None:
        saved = d / f"run{k}.json"
        if saved.exists():
            return read_json(saved)
        source = prompts.extract_program(answer)
        res = {"status": "no_program", "seconds": 0.0, "seed": t.seed, "output_tail": "",
               "program": None, "candidate": None, "candidate_written": False}
        if source is not None:
            if self.stop.is_set():
                return None
            if self.now() >= DEADLINE:
                self.halt(EXIT_OK, "the deadline has passed, no new program starts")
                return None
            marker = d / f"run{k}.started"
            if marker.exists():  # the host or Docker stopped while this program was running
                self.log("repeated_runs.jsonl", {"time": stamp(), "trial": t.id, "step": f"run{k}", "first": marker.read_text().strip()})
            write_atomic(marker, stamp())
            began = time.monotonic()
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                try:
                    r = self.run_program(source, t.seed, Path(tmp))
                except (SandboxError, OSError) as e:
                    # A program that started is never run again, unless Docker or the host itself stopped.
                    seconds, down = time.monotonic() - began, self.docker_down()
                    died = isinstance(e, ContainerDied)
                    self.fail(t.id, f"run{k}", "docker_down" if down else "container_died" if died else "sandbox", str(e))
                    if down or not died:
                        if type(e) is SandboxError:  # it never started, so the next try is not a repeat
                            marker.unlink()
                        self.halt(EXIT_SANDBOX, "the sandbox or Docker failed: " + clean(str(e)))
                        return None
                    r = RunResult("error:no result", seconds, "", None)
                output = Path(tmp) / "output.txt"
                if output.exists():
                    (d / f"run{k}.output.gz").write_bytes(gzip.compress(output.read_bytes(), mtime=0))
                raw = r.candidate_path.read_bytes() if r.candidate_path else None
            res.update(status=r.status, seconds=r.seconds, output_tail=r.output_tail, program=source,
                       candidate_written=raw is not None or r.candidate_problem is not None)
            if r.candidate_problem:
                res["candidate_problem"] = r.candidate_problem
            if raw is not None:
                try:
                    res["candidate"] = raw.decode("utf-8")
                except UnicodeDecodeError:
                    res.update(candidate_problem="not_utf8", candidate_base64=base64.b64encode(raw).decode())
        write_json(saved, res)
        (d / f"run{k}.started").unlink(missing_ok=True)
        return res

    # -- one trial
    def trial(self, t: Trial) -> None:
        d = self.dir / t.id
        d.mkdir(parents=True, exist_ok=True)
        if (d / "incomplete.json").exists():
            return
        history, text = [], prompts.call1(t.problem, t.condition)
        for n in (1, 2, 3):
            answer = self.call(t, d, n, text, history)
            if answer is None:
                return
            history += [{"role": "user", "text": text}, {"role": "assistant", "text": answer}]
            if n == 3:
                return
            res = self.program(t, d, n, answer)
            if res is None:
                return
            shown = (prompts.program_result(n, res["status"], res["seconds"], res["candidate_written"], res["output_tail"])
                     if res["program"] is not None else prompts.no_program(n))
            text = prompts.call2(shown) if n == 1 else prompts.call3(shown)

    def run(self, workers: int) -> int:
        queue = iter(self.trials)
        errors, qlock = [], threading.Lock()

        def work():
            while not self.stop.is_set():
                with qlock:
                    t = next(queue, None)
                    if t and not (self.dir / t.id).exists():
                        self.log("started.jsonl", {"time": stamp(), "trial": t.id})
                        (self.dir / t.id).mkdir()
                if t is None:
                    return
                try:
                    self.trial(t)
                except BaseException as e:  # a worker must never die silently
                    errors.append(e)
                    self.stop.set()
                    return

        threads = [threading.Thread(target=work) for _ in range(workers)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        if errors:
            raise errors[0]
        return self.code


def run(phase: str, workers: int, *, trials: list[Trial], ask, run_program, data_dir: Path = DATA,
        preflight=None, now=utcnow, sleep=None, caps: tuple[int, int] | None = None, alive=pid_alive) -> int:
    max_trials, max_calls = caps or CAPS[phase]
    if not 1 <= workers <= MAX_WORKERS:
        raise Refused(f"workers must be between 1 and {MAX_WORKERS}")
    lock = data_dir / "runner.lock"
    acquire_lock(lock, alive)
    try:
        phase_dir = data_dir / phase
        phase_dir.mkdir(parents=True, exist_ok=True)
        odd = [f"{f.parent.name}/{f.name}" for f in phase_dir.glob("*/*.unexpected.json")]
        if odd:
            raise Refused("unexpected replies need a decision first: " + ", ".join(odd))
        if preflight:
            try:
                preflight()
            except SandboxError as e:
                print(str(e), file=sys.stderr)
                return EXIT_SANDBOX
        (data_dir / "PAUSED.json").unlink(missing_ok=True)  # running again is the resume
        runner = Runner(phase_dir, trials[:max_trials], ask, run_program, now=now, sleep=sleep, max_calls=max_calls,
                        preflight=preflight)
        code = runner.run(workers)
        print(runner.message, file=sys.stderr)
        return code
    finally:
        release_lock(lock)


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="python -m voidh.runner")
    ap.add_argument("--phase", choices=["main", "pilot"], required=True)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args(argv)
    if not 1 <= args.workers <= MAX_WORKERS:
        ap.error(f"--workers must be between 1 and {MAX_WORKERS}")
    return args


def keep_awake() -> None:
    """Ask Windows not to sleep while this process runs. It ends with the process and changes no setting."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)


def main(argv=None) -> int:
    from .model import ask
    from .sandbox import run_program
    args = parse_args(argv)
    keep_awake()
    try:
        return run(args.phase, args.workers, trials=trials_for(args.phase), ask=ask,
                   run_program=run_program, preflight=check_docker)
    except Refused as e:
        print("refused: " + str(e), file=sys.stderr)
        return EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main())
