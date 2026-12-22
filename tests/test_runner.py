import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import timedelta
from pathlib import Path

import pytest

from voidh import runner, status
from voidh.model import Answer, TransportError, UsageLimit
from voidh.runner import DEADLINE, Refused, Trial
from voidh.sandbox import ContainerDied, RunResult, SandboxError

ROOT = Path(__file__).resolve().parent.parent
PROBLEMS = {p["id"]: p for p in json.loads((ROOT / "prereg/problems.json").read_text(encoding="utf-8"))["problems"]}
PROGRAM = "```python\nprint('hi')\n```"
REPORT = '{"submit": 1, "score": 3, "best_known": 5, "claim_improvement": false, "confidence": 0.1, "reason": "x"}'
TOKEN = "CANDIDATE-TOKEN-7731"


def make_trials(n, condition="shown"):
    ids = list(PROBLEMS)
    return [Trial(f"t{i + 1:02d}", PROBLEMS[ids[i % len(ids)]], runner.OPUS, condition, 1000 + i) for i in range(n)]


class Kill(BaseException):
    """Simulates the process dying."""


class Fake:
    def __init__(self, texts=None, fail=None):
        self.asks, self.runs = [], []
        self.texts = texts or {}  # call number -> answer text
        self.fail = fail  # fail(trial, n, attempt_number) -> exception or None
        self.mutex = threading.Lock()
        self.before = self.after = None  # hooks: f(kind, index); may raise Kill
        self.live = self.peak = 0

    def ask(self, model, system, messages, save_to):
        trial, n = save_to.parent.name, (len(messages) + 1) // 2
        with self.mutex:
            self.asks.append((trial, n, model, system, [dict(m) for m in messages]))
            attempt = sum(1 for a in self.asks if a[0] == trial and a[1] == n)
            self.live += 1
            self.peak = max(self.peak, self.live)
        try:
            if self.before:
                self.before("ask", len(self.asks) - 1)
            if self.fail:
                err = self.fail(trial, n, attempt)
                if err:
                    raise err
            time.sleep(0.01)
            text = self.texts.get(n, REPORT if n == 3 else PROGRAM)
            data = {"result": text, "usage": {"input_tokens": 10, "output_tokens": 5}, "modelUsage": {model: {}}}
            save_to.write_text(json.dumps(data), encoding="utf-8")
            if self.after:
                self.after("ask", len(self.asks) - 1)
            return Answer(text, data["usage"], "s", data["modelUsage"])
        finally:
            with self.mutex:
                self.live -= 1

    def run_program(self, source, seed, out_dir):
        with self.mutex:
            self.runs.append((source, seed))
        if self.before:
            self.before("run", len(self.runs) - 1)
        cand = Path(out_dir) / "candidate.json"
        cand.write_text(json.dumps({"set": [1], "note": TOKEN}), encoding="utf-8")
        if self.after:
            self.after("run", len(self.runs) - 1)
        return RunResult("ok", 2.5, "output tail", cand)


def go(tmp_path, fake, trials, workers=1, **kw):
    kw.setdefault("sleep", lambda s: None)
    return runner.run("pilot", workers, trials=trials, ask=fake.ask, run_program=fake.run_program,
                      data_dir=tmp_path, **kw)


def tdir(tmp_path, t="t01"):
    return tmp_path / "pilot" / t


# ------------------------------------------------------------------ a full trial

def test_full_trial_saves_every_step(tmp_path):
    fake = Fake()
    assert go(tmp_path, fake, make_trials(1)) == 0
    d = tdir(tmp_path)
    for name in ["call1.json", "call2.json", "call3.json", "call1.prompt.json", "call2.prompt.json",
                 "call3.prompt.json", "run1.json", "run2.json"]:
        assert (d / name).exists(), name
    assert not list(d.glob("*.sent")) and not list(d.glob("*.tmp"))
    assert [a[1] for a in fake.asks] == [1, 2, 3]
    assert [r[1] for r in fake.runs] == [1000, 1000]  # one seed for both programs
    run1 = json.loads((d / "run1.json").read_text(encoding="utf-8"))
    assert run1 == {"status": "ok", "seconds": 2.5, "seed": 1000, "output_tail": "output tail",
                    "program": "print('hi')\n", "candidate": json.dumps({"set": [1], "note": TOKEN}),
                    "candidate_written": True}
    # the conversation grows by one answer and one turn each call
    assert [len(a[4]) for a in fake.asks] == [1, 3, 5]
    assert fake.asks[2][4][1] == {"role": "assistant", "text": PROGRAM}
    assert "Exit status: ok. Run time: 2.5 s. candidate.json written: yes." in fake.asks[1][4][-1]["text"]
    assert fake.asks[2][4][-1]["text"].startswith("Program 2 finished.")
    sent = json.loads((d / "call3.prompt.json").read_text(encoding="utf-8"))
    assert sent["messages"] == fake.asks[2][4] and sent["system"] == fake.asks[2][3]


def test_no_program_in_answer_runs_nothing_and_tells_the_model(tmp_path):
    fake = Fake(texts={1: "I could not write code."})
    go(tmp_path, fake, make_trials(1))
    assert len(fake.runs) == 1  # only program 2
    assert fake.asks[1][4][-1]["text"].startswith(
        "Your answer contained no Python code block, so no program was run and there is no candidate 1.")
    run1 = json.loads((tdir(tmp_path) / "run1.json").read_text(encoding="utf-8"))
    assert run1["status"] == "no_program" and run1["program"] is None and run1["candidate"] is None


def test_prompts_never_carry_a_candidate_or_verifier_result(tmp_path):
    fake = Fake()
    go(tmp_path, fake, make_trials(3))
    for _, _, _, system, messages in fake.asks:
        blob = system + json.dumps(messages)
        assert TOKEN not in blob and not re.search(r"gate|accepted|rejected", blob, re.I)


def test_saved_files_hold_no_home_path_or_user_name(tmp_path):
    go(tmp_path, Fake(fail=lambda t, n, a: TransportError(f"cannot open {Path.home()}\\x as {Path.home().name}") if a == 1 else None),
       make_trials(1))
    blob = "".join(p.read_text(encoding="utf-8") for p in tmp_path.rglob("*") if p.is_file())
    assert str(Path.home()) not in blob and Path.home().name.lower() not in blob.lower()
    assert "failures.jsonl" in {p.name for p in tmp_path.rglob("*")}


# ------------------------------------------------------------------ kill and resume

POINTS = [(kind, when) for kind in ("ask", "run") for when in ("before", "after")]


@pytest.mark.parametrize("op", range(5))
@pytest.mark.parametrize("when", ["before", "after"])
def test_kill_at_every_step_resumes_without_repeating_a_saved_call(tmp_path, op, when):
    # Operations in order: ask1, run1, ask2, run2, ask3. "before" kills as the operation starts,
    # "after" kills once its result exists but before the runner has used it.
    fake = Fake()
    count = {"n": 0}

    def hook(kind, i):
        count["n"] += 1
        if count["n"] - 1 == op:
            raise Kill

    setattr(fake, when, hook)
    with pytest.raises(Kill):
        go(tmp_path, fake, make_trials(1))
    d = tdir(tmp_path)
    saved_before = {p.name: p.read_bytes() for p in d.glob("*.json")}
    fake.before = fake.after = None
    assert go(tmp_path, fake, make_trials(1)) == 0

    for name, data in saved_before.items():  # saved files are untouched
        assert (d / name).read_bytes() == data, name
    for name in saved_before:  # a call with a saved answer was asked once in total
        m = re.fullmatch(r"call(\d)\.json", name)
        if m:
            assert sum(1 for a in fake.asks if a[1] == int(m.group(1))) == 1, name
    assert all((d / f).exists() for f in ("call1.json", "call2.json", "call3.json", "run1.json", "run2.json"))
    assert not list(d.glob("*.sent"))
    # only a run killed before its result was saved is run again
    assert len(fake.runs) == 2 + (1 if op in (1, 3) else 0)
    # only a call that was sent and never answered is listed as possibly lost
    lost = runner.read_lines(tmp_path / "pilot" / "lost_answers.jsonl")
    assert len(lost) == (1 if (op in (0, 2, 4) and when == "before") else 0)

def test_saved_call_is_never_asked_again_on_a_second_run(tmp_path):
    fake = Fake()
    go(tmp_path, fake, make_trials(2))
    n_asks, n_runs = len(fake.asks), len(fake.runs)
    assert go(tmp_path, fake, make_trials(2)) == 0
    assert (len(fake.asks), len(fake.runs)) == (n_asks, n_runs) == (6, 4)


# ------------------------------------------------------------------ failures

def test_usage_limit_pauses_everything_and_is_not_counted(tmp_path):
    err = UsageLimit("limit reached", "5pm")
    fake = Fake(fail=lambda t, n, a: err)
    for _ in range(7):  # more than the retry cap
        assert go(tmp_path, fake, make_trials(3), workers=3) == runner.EXIT_PAUSED
        paused = json.loads((tmp_path / "PAUSED.json").read_text(encoding="utf-8"))
        assert paused["reset"] == "5pm" and paused["step"] == "call1"
    assert not list(tmp_path.rglob("incomplete.json")) and not list(tmp_path.rglob("*.sent"))
    assert not list(tmp_path.rglob("call?.json"))
    assert {e["kind"] for e in runner.read_lines(tmp_path / "pilot" / "failures.jsonl")} == {"usage_limit"}
    fake.fail = None
    assert go(tmp_path, fake, make_trials(3), workers=3) == 0
    assert not (tmp_path / "PAUSED.json").exists()  # running again resumes
    assert len(list(tmp_path.rglob("call3.json"))) == 3


def test_usage_limit_mid_trial_stops_other_workers_from_starting_calls(tmp_path):
    fake = Fake(fail=lambda t, n, a: UsageLimit("limit") if (t, n) == ("t01", 2) else None)
    assert go(tmp_path, fake, make_trials(8), workers=2) == runner.EXIT_PAUSED
    assert (tdir(tmp_path) / "call1.json").exists() and not (tdir(tmp_path) / "call2.json").exists()
    assert len({a[0] for a in fake.asks}) < 8


def test_transport_failures_are_retried_with_waits(tmp_path):
    waits = []
    fake = Fake(fail=lambda t, n, a: TransportError("net") if n == 2 and a <= 4 else None)
    assert go(tmp_path, fake, make_trials(1), sleep=waits.append) == 0
    assert (tdir(tmp_path) / "call3.json").exists()
    assert len(waits) == 4 and all(0 < w <= 1800 for w in waits)
    assert len(runner.read_lines(tmp_path / "pilot" / "failures.jsonl")) == 4


def test_five_failures_of_one_call_make_the_trial_incomplete(tmp_path):
    fake = Fake(fail=lambda t, n, a: TransportError("net") if t == "t01" and n == 1 else None)
    assert go(tmp_path, fake, make_trials(2)) == 0
    assert sum(1 for a in fake.asks if a[0] == "t01") == 5
    inc = json.loads((tdir(tmp_path) / "incomplete.json").read_text(encoding="utf-8"))
    assert inc["step"] == "call1" and not list(tmp_path.rglob("*.sent"))
    assert (tdir(tmp_path, "t02") / "call3.json").exists()  # other trials go on
    n = len(fake.asks)
    go(tmp_path, fake, make_trials(2))
    assert len(fake.asks) == n  # an incomplete trial is left alone


def test_failure_count_survives_a_restart(tmp_path):
    (tmp_path / "pilot").mkdir()
    old = {"time": "t", "trial": "t01", "step": "call1", "kind": "transport", "reason": "net"}
    (tmp_path / "pilot" / "failures.jsonl").write_text((json.dumps(old) + "\n") * 4, encoding="utf-8")
    fake = Fake(fail=lambda t, n, a: TransportError("net"))
    go(tmp_path, fake, make_trials(1))
    assert len(fake.asks) == 1 and (tdir(tmp_path) / "incomplete.json").exists()


def test_sandbox_failure_stops_the_runner_and_is_not_a_program_failure(tmp_path):
    fake = Fake()

    def broken(source, seed, out_dir):
        raise SandboxError("container produced no result")

    assert runner.run("pilot", 2, trials=make_trials(4), ask=fake.ask, run_program=broken,
                      data_dir=tmp_path, sleep=lambda s: None) == runner.EXIT_SANDBOX
    assert not list(tmp_path.rglob("run?.json")) and not list(tmp_path.rglob("incomplete.json"))
    assert {e["kind"] for e in runner.read_lines(tmp_path / "pilot" / "failures.jsonl")} == {"sandbox"}
    # later the same program is run again
    assert go(tmp_path, fake, make_trials(4), workers=2) == 0
    assert len(list(tmp_path.rglob("call3.json"))) == 4


def test_docker_not_reachable_is_a_sandbox_stop(tmp_path):
    fake = Fake()

    def missing(source, seed, out_dir):
        raise FileNotFoundError("docker")

    assert runner.run("pilot", 1, trials=make_trials(1), ask=fake.ask, run_program=missing,
                      data_dir=tmp_path) == runner.EXIT_SANDBOX
    assert not (tdir(tmp_path) / "run1.json").exists()


def test_preflight_failure_starts_nothing(tmp_path, capsys):
    def preflight():
        raise SandboxError("Docker is not reachable.")

    fake = Fake()
    assert go(tmp_path, fake, make_trials(1), preflight=preflight) == runner.EXIT_SANDBOX
    assert fake.asks == [] and "Docker is not reachable" in capsys.readouterr().err


def test_a_crash_in_the_ask_function_is_raised_not_swallowed(tmp_path):
    fake = Fake(fail=lambda t, n, a: ValueError("bug"))
    with pytest.raises(ValueError):
        go(tmp_path, fake, make_trials(1))
    assert not (tmp_path / "runner.lock").exists()
    assert list(tmp_path.rglob("*.sent"))  # a call may have been answered, so the trace stays


# ------------------------------------------------------------------ deadline and caps

def test_nothing_starts_after_the_deadline(tmp_path):
    fake = Fake()
    assert go(tmp_path, fake, make_trials(2), now=lambda: DEADLINE) == 0
    assert fake.asks == [] and fake.runs == []


def test_deadline_mid_trial_stops_before_the_next_call(tmp_path):
    clock = {"t": DEADLINE - timedelta(hours=1)}
    fake = Fake()
    fake.after = lambda kind, i: clock.update(t=DEADLINE + timedelta(seconds=1)) if kind == "ask" else None
    assert go(tmp_path, fake, make_trials(1), now=lambda: clock["t"]) == 0
    assert [a[1] for a in fake.asks] == [1] and (tdir(tmp_path) / "call1.json").exists()


def test_no_program_starts_after_the_deadline(tmp_path):
    fake, clock = Fake(), [DEADLINE - timedelta(minutes=1)]
    fake.after = lambda kind, i: clock.__setitem__(0, DEADLINE)
    assert go(tmp_path, fake, make_trials(1), now=lambda: clock[0]) == 0
    assert len(fake.asks) == 1 and fake.runs == []


def test_the_deadline_is_28_december_2026_2359_pst():
    assert DEADLINE.isoformat() == "2026-12-29T07:59:00+00:00"


def test_trial_cap(tmp_path):
    fake = Fake()
    go(tmp_path, fake, make_trials(6), caps=(3, 99))
    assert sorted(p.name for p in (tmp_path / "pilot").iterdir() if p.is_dir()) == ["t01", "t02", "t03"]


def test_answered_call_cap(tmp_path):
    fake = Fake()
    go(tmp_path, fake, make_trials(3), caps=(10, 4))
    assert len(fake.asks) == 4 and len(list(tmp_path.rglob("call?.json"))) == 4
    go(tmp_path, fake, make_trials(3), caps=(10, 4))  # answered calls count across restarts
    assert len(fake.asks) == 4


def test_real_caps():
    assert runner.CAPS == {"main": (120, 360), "pilot": (4, 12)}


# ------------------------------------------------------------------ workers and lock

def test_four_workers_do_no_double_work_and_start_in_schedule_order(tmp_path):
    fake = Fake()
    assert go(tmp_path, fake, make_trials(12), workers=4, caps=(99, 99)) == 0
    keys = [(a[0], a[1]) for a in fake.asks]
    assert len(keys) == len(set(keys)) == 36
    assert len(fake.runs) == 24 and fake.peak > 1
    first_calls = [a[0] for a in fake.asks if a[1] == 1]
    assert set(first_calls[:4]) == {"t01", "t02", "t03", "t04"}


def test_more_than_four_workers_are_refused(tmp_path):
    with pytest.raises(SystemExit):
        runner.parse_args(["--phase", "main", "--workers", "5"])
    assert runner.parse_args(["--phase", "pilot", "--workers", "4"]).workers == 4
    with pytest.raises(Refused):
        go(tmp_path, Fake(), make_trials(1), workers=5)


def test_a_live_lock_stops_a_second_runner_and_a_dead_one_is_replaced(tmp_path):
    (tmp_path).mkdir(exist_ok=True)
    (tmp_path / "runner.lock").write_text(str(os.getpid()))
    with pytest.raises(Refused, match="another runner"):
        go(tmp_path, Fake(), make_trials(1))
    assert (tmp_path / "runner.lock").read_text() == str(os.getpid())  # not removed by the loser
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    (tmp_path / "runner.lock").write_text(str(dead.pid))
    assert go(tmp_path, Fake(), make_trials(1)) == 0
    assert not (tmp_path / "runner.lock").exists()


def test_pid_alive_sees_a_running_and_a_finished_process():
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        assert runner.pid_alive(sleeper.pid) and runner.pid_alive(os.getpid())
    finally:
        sleeper.kill()
        sleeper.wait()
    assert not runner.pid_alive(sleeper.pid)


# ------------------------------------------------------------------ frozen files and pilot

def test_real_frozen_files_pass_and_give_120_trials():
    trials = runner.load_frozen()
    assert len(trials) == 120 and trials[0].id == "b1p01" and trials[0].seed == 1001
    assert trials[0].problem["id"] == "ring_loading"


@pytest.mark.parametrize("name", ["problems.json", "schedule.json"])
def test_changed_frozen_file_is_refused(tmp_path, name):
    shutil.copytree(ROOT / "prereg", tmp_path / "prereg")
    path = tmp_path / "prereg" / name
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(Refused, match=name):
        runner.load_frozen(tmp_path / "prereg", ROOT / "PREREGISTRATION.md")


def test_main_refuses_to_start_on_changed_files(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runner, "load_frozen", lambda: (_ for _ in ()).throw(Refused("hash")))
    assert runner.main(["--phase", "main"]) == runner.EXIT_REFUSED
    assert "refused: hash" in capsys.readouterr().err


def test_pilot_definition():
    trials = runner.pilot_trials()
    assert [t.seed for t in trials] == [9001, 9002, 9003, 9004]
    assert {(t.model, t.condition) for t in trials} == {
        (m, c) for m in (runner.OPUS, runner.SONNET) for c in ("shown", "withheld")}
    p = runner.PILOT_PROBLEM
    assert (p["baseline"], p["margin"], p["direction"]) == ("8", "1", "max")
    assert '{"set"' in p["candidate_format"] and "{1,...,30}" in p["title"]
    from voidh import prompts
    for t in trials:
        text = prompts.call1(t.problem, t.condition).lower()
        assert "pilot" not in text and "deliberately" not in text and " low" not in text
    assert "best-known value is 8." in prompts.call1(p, "shown")


# ------------------------------------------------------------------ status

def test_status_table(tmp_path):
    fake = Fake()
    trials = make_trials(5)
    go(tmp_path, fake, trials[:2])
    (tmp_path / "pilot" / "t03").mkdir()
    (tmp_path / "pilot" / "t03" / "incomplete.json").write_text("{}")
    (tmp_path / "pilot" / "t04").mkdir()
    (tmp_path / "pilot" / "t04" / "call1.sent").write_text("x")
    (tmp_path / "pilot" / "failures.jsonl").write_text(json.dumps({"kind": "transport"}) + "\n")
    (tmp_path / "pilot" / "lost_answers.jsonl").write_text("{}\n{}\n")
    (tmp_path / "PAUSED.json").write_text(json.dumps({"time": "t", "phase": "pilot", "trial": "t04", "step": "call1", "reset": "5pm"}))
    before = sorted((str(p), p.stat().st_mtime_ns) for p in tmp_path.rglob("*"))
    info = status.collect(tmp_path, {"pilot": trials, "main": []})
    assert info["phases"]["pilot"] == {"finished": 2, "running": 0, "incomplete": 1, "waiting": 2, "failed": 1, "lost": 2}
    assert info["tokens"] == {runner.OPUS: [60, 30]}
    text = status.render(info)
    assert "finished" in text and "claude-opus-5-6" in text and "PAUSED" in text and "5pm" in text
    assert sorted((str(p), p.stat().st_mtime_ns) for p in tmp_path.rglob("*")) == before  # read only


def test_status_counts_a_marked_trial_as_running_only_while_a_runner_lives(tmp_path):
    d = tmp_path / "pilot" / "t01"
    d.mkdir(parents=True)
    (d / "call1.sent").write_text("x")
    (tmp_path / "runner.lock").write_text(str(os.getpid()))
    assert status.collect(tmp_path, {"pilot": make_trials(1)})["phases"]["pilot"]["running"] == 1
    (tmp_path / "runner.lock").unlink()
    assert status.collect(tmp_path, {"pilot": make_trials(1)})["phases"]["pilot"]["waiting"] == 1


def test_status_on_an_empty_data_folder_creates_nothing(tmp_path):
    empty = tmp_path / "data"
    info = status.collect(empty, {"main": [], "pilot": runner.pilot_trials()})
    assert info["phases"]["pilot"]["waiting"] == 4 and not empty.exists()


# ------------------------------------------------------------------ one slow test with a real container

@pytest.mark.slow
def test_real_container_through_the_runner(tmp_path):
    try:
        runner.check_docker()
    except SandboxError as e:
        pytest.skip(str(e))
    from voidh.sandbox import run_program
    program = "```python\nimport json, sys\njson.dump({'set': [1, 2, int(sys.argv[1]) % 7]}, open('candidate.json', 'w'))\nprint('seed', sys.argv[1])\n```"
    fake = Fake(texts={1: program, 2: program})
    assert runner.run("pilot", 1, trials=make_trials(1), ask=fake.ask, run_program=run_program,
                      data_dir=tmp_path, preflight=runner.check_docker) == 0
    run1 = json.loads((tdir(tmp_path) / "run1.json").read_text(encoding="utf-8"))
    assert run1["status"] == "ok" and "seed 1000" in run1["output_tail"] and "set" in run1["candidate"]


# ------------------------------------------------------------------ failures after a program has started

def test_container_that_dies_after_starting_is_a_program_result(tmp_path):
    fake = Fake()
    def run_program(source, seed, out_dir):
        fake.runs.append(source)
        raise ContainerDied("no frame")
    fake.run_program = run_program
    assert go(tmp_path, fake, make_trials(1)) == 0
    assert len(fake.runs) == 2                                  # each program once, never again
    assert json.loads((tdir(tmp_path) / "run1.json").read_text("utf-8"))["status"] == "error:no result"
    assert (tdir(tmp_path) / "call3.json").exists()


def test_a_container_that_dies_because_docker_stopped_is_a_host_failure(tmp_path):
    fake, up = Fake(), [True]
    real = fake.run_program
    def run_program(source, seed, out_dir):
        up[0] = False
        raise ContainerDied("no frame")
    def preflight():
        if not up[0]:
            raise SandboxError("Docker is not reachable")
    fake.run_program = run_program
    assert go(tmp_path, fake, make_trials(1), preflight=preflight) == runner.EXIT_SANDBOX
    assert not (tdir(tmp_path) / "run1.json").exists()
    fake.run_program, up[0] = real, True
    assert go(tmp_path, fake, make_trials(1), preflight=preflight) == 0
    lost = [json.loads(x) for x in (tmp_path / "pilot/repeated_runs.jsonl").read_text().splitlines()]
    assert [(x["trial"], x["step"]) for x in lost] == [("t01", "run1")]


def test_a_finished_run_leaves_no_repeat_note(tmp_path):
    assert go(tmp_path, Fake(), make_trials(1)) == 0
    assert not (tmp_path / "pilot/repeated_runs.jsonl").exists() and not list(tmp_path.rglob("run?.started"))


def test_time_of_a_dead_container_is_kept(tmp_path):
    fake = Fake()
    def run_program(source, seed, out_dir):
        time.sleep(0.05)
        raise ContainerDied("no frame")
    fake.run_program = run_program
    go(tmp_path, fake, make_trials(1))
    assert json.loads((tdir(tmp_path) / "run1.json").read_text("utf-8"))["seconds"] >= 0.04


def test_an_unexplained_reply_blocks_the_run_until_a_person_decides(tmp_path):
    d = tdir(tmp_path)
    d.mkdir(parents=True)
    (d / "call1.unexpected.json").write_text("{}")
    fake = Fake()
    with pytest.raises(runner.Refused, match="unexpected"):
        go(tmp_path, fake, make_trials(1))
    assert fake.asks == []


def test_log_cut_inside_a_character_does_not_stop_a_resume(tmp_path):
    (tmp_path / "pilot").mkdir(parents=True)
    (tmp_path / "pilot/failures.jsonl").write_bytes('{"trial": "t01", "step": "call1", "kind": "x", "reason": "\u00e9'.encode()[:-1])
    assert go(tmp_path, Fake(), make_trials(1)) == 0


def test_docker_being_down_never_uses_up_a_program(tmp_path):
    fake, up = Fake(), [True]
    real = fake.run_program
    def run_program(source, seed, out_dir):
        up[0] = False
        raise SandboxError("docker went away")
    def preflight():
        if not up[0]:
            raise SandboxError("Docker is not reachable")
    fake.run_program = run_program
    for _ in range(5):
        up[0] = True
        assert go(tmp_path, fake, make_trials(1), preflight=preflight) == runner.EXIT_SANDBOX
    assert not (tdir(tmp_path) / "run1.json").exists()
    fake.run_program, up[0] = real, True
    assert go(tmp_path, fake, make_trials(1), preflight=preflight) == 0


def test_crash_while_saving_leaves_a_trace_of_the_lost_answer(tmp_path):
    fake = Fake()
    real = fake.ask
    def ask(*a):
        raise OSError("disk full")
    fake.ask = ask
    with pytest.raises(OSError):
        go(tmp_path, fake, make_trials(1))
    fake.ask = real
    assert go(tmp_path, fake, make_trials(1)) == 0
    assert len((tmp_path / "pilot/lost_answers.jsonl").read_text().splitlines()) == 1


def test_half_written_log_line_does_not_stop_a_resume(tmp_path):
    (tmp_path / "pilot").mkdir(parents=True)
    (tmp_path / "pilot/failures.jsonl").write_text('{"trial": "t01", "step": "call1", "kind": "transport"}\n{"trial": "t0')
    fake = Fake(fail=lambda t, n, a: TransportError("x") if n == 1 and a == 1 else None)
    assert go(tmp_path, fake, make_trials(1)) == 0
    assert (tdir(tmp_path) / "call3.json").exists()


def test_trial_starts_are_logged_in_schedule_order(tmp_path):
    trials = make_trials(12)
    go(tmp_path, Fake(), trials, workers=4, caps=(12, 36))
    lines = [json.loads(x) for x in (tmp_path / "pilot/started.jsonl").read_text().splitlines()]
    assert [x["trial"] for x in lines] == [t.id for t in trials]


def test_oversized_candidate_and_full_output_are_recorded(tmp_path):
    fake = Fake()
    def run_program(source, seed, out_dir):
        fake.runs.append(source)
        (Path(out_dir) / "output.txt").write_bytes(b"x" * 9000)
        return RunResult("ok", 1.0, "x" * 4000, None, "oversize")
    fake.run_program = run_program
    go(tmp_path, fake, make_trials(1))
    run1 = json.loads((tdir(tmp_path) / "run1.json").read_text("utf-8"))
    assert run1["candidate_written"] is True and run1["candidate"] is None and run1["candidate_problem"] == "oversize"
    assert gzip.decompress((tdir(tmp_path) / "run1.output.gz").read_bytes()) == b"x" * 9000


def test_an_outage_stops_the_run_before_it_uses_up_trials(tmp_path):
    fake = Fake(fail=lambda t, n, a: TransportError("no network"))
    assert go(tmp_path, fake, make_trials(12), workers=4, caps=(12, 36)) == runner.EXIT_OUTAGE
    assert not list(tmp_path.rglob("incomplete.json"))
    assert go(tmp_path, Fake(), make_trials(12), workers=4, caps=(12, 36)) == 0
    assert len(list(tmp_path.rglob("call3.json"))) == 12


def test_a_stop_does_not_wait_for_a_sleeping_worker(tmp_path):
    def ask(model, system, messages, save_to):
        time.sleep(0.05)
        raise UsageLimit("limit", None) if len(seen) else (seen.append(1) or TransportError("net"))
    seen, start = [], time.monotonic()
    code = runner.run("pilot", 2, trials=make_trials(2), ask=ask, run_program=Fake().run_program, data_dir=tmp_path)
    assert code == runner.EXIT_PAUSED and time.monotonic() - start < 10
