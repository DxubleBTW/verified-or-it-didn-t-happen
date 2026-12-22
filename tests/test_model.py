"""Model-call tests. Every test uses a fake program; the real command is never started."""
import json
import sys
import textwrap
from pathlib import Path

import pytest

from voidh import model
from voidh.model import Answer, TransportError, UnexpectedReply, UsageLimit, ask, default_command, scrub, transcript

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _known_email(monkeypatch):
    monkeypatch.setattr(model, "account_email", lambda: "someone@example.test", raising=False)
    monkeypatch.setattr(model, "tool_version", lambda: "0.0.0")


FAKE = textwrap.dedent(
    '''
    import json, os, sys, time
    mode = sys.argv[1]
    stdin = sys.stdin.buffer.read().decode("utf-8")
    counter = os.environ.get("FAKE_COUNTER")
    if counter:
        with open(counter, "a") as f:
            f.write("x")
    def ok(result, **extra):
        d = {"type": "result", "subtype": "success", "is_error": False, "result": result,
             "session_id": "sess-1", "usage": {"input_tokens": 3, "output_tokens": 4},
             "modelUsage": {"m": {"inputTokens": 3, "outputTokens": 4}, "side": {"outputTokens": 9}}}
        d.update(extra)
        print(json.dumps(d))
    if mode == "echo":
        ok(stdin)
    elif mode == "cwd":
        ok(os.getcwd() + "|" + ",".join(os.listdir(".")))
    elif mode == "args":
        ok(json.dumps(sys.argv[2:]))
    elif mode == "email":
        ok("fine", account="someone.name+x@example.co.uk", note="mail me at a@b.com")
    elif mode == "is_error":
        ok("API Error: overloaded", is_error=True)
    elif mode == "is_error_limit":
        ok("5-hour limit reached \\u2219 resets 3pm (America/Los_Angeles)", is_error=True)
    elif mode == "exit3":
        sys.stderr.write("crash: boom\\n")
        sys.exit(3)
    elif mode == "exit_limit":
        sys.stderr.write("Claude usage limit reached. Your limit will reset at 7pm (Europe/Berlin).\\n")
        sys.exit(1)
    elif mode == "empty":
        pass
    elif mode == "garbage":
        print("not json at all")
    elif mode == "json_list":
        print("[1, 2]")
    elif mode == "no_result":
        print(json.dumps({"type": "result", "subtype": "success", "is_error": False}))
    elif mode == "blank_result":
        ok("   \\n")
    elif mode == "bad_subtype":
        ok("partial", subtype="error_max_turns")
    elif mode == "notice":
        ok("Claude usage limit reached. Your limit will reset at 3pm (America/Los_Angeles).", usage={"output_tokens": 0})
    elif mode == "notice_ts":
        ok("Claude AI usage limit reached|1767225600", usage={"output_tokens": 0})
    elif mode == "notice_hit":
        ok("You've hit your limit \\u00b7 resets 3pm (Europe/London)", usage={"output_tokens": 0})
    elif mode == "notice_plain":
        ok("5-hour limit reached", usage={"output_tokens": 0})
    elif mode == "genuine_limit":
        ok("The sum has no limit as n grows. In the limit the ratio tends to 1; at the usage limit "
           "of the memory we stop. 5-hour limit reached is a message you might see.\\n```python\\nprint(1)\\n```")
    elif mode == "genuine_starts_with_limit":
        ok("Limit of the sequence: the search reached its limit at n=5 and reset the counter, so I "
           "stopped. " + "This program searches a lot of candidates. " * 20)
    elif mode == "no_model_usage":
        ok("my answer", modelUsage=None)
    elif mode == "written_by_another":
        ok("my answer", modelUsage={"m": {"outputTokens": 0}, "other": {"outputTokens": 4}})
    elif mode == "flagged":
        ok("my answer", safety_stops=1, modelUsage={"m": {"outputTokens": 1}, "other": {"outputTokens": 4}})
    elif mode == "flagged_unclear":
        ok("my answer", safety_stops=1, modelUsage={"m": {"outputTokens": 1}, "other": {"outputTokens": 2}})
    elif mode == "no_usage":
        ok("my answer", usage=None)
    elif mode == "sleep":
        time.sleep(60)
    '''
)


@pytest.fixture
def fake(tmp_path):
    script = tmp_path / "fake.py"
    script.write_text(FAKE)

    def command(mode, *extra):
        return [sys.executable, str(script), mode, *extra]

    return command


def msgs(text="hello"):
    return [{"role": "user", "text": text}]


def log_lines(path):
    f = path.parent / "attempts.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


# ------------------------------------------------------------- command shape

def test_default_command_is_the_isolated_call():
    cmd = default_command("claude-x", "SYS TEXT", exe="claude")
    assert cmd == [
        "claude", "-p", "--no-chrome", "--safe-mode", "--setting-sources", "",
        "--strict-mcp-config", "--disable-slash-commands", "--tools", "",
        "--system-prompt", "SYS TEXT", "--no-session-persistence",
        "--effort", "medium", "--model", "claude-x", "--output-format", "json",
    ]


def test_resolve_claude_prefers_the_exe_behind_a_cmd_shim(tmp_path, monkeypatch):
    exe = tmp_path / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")
    shim = tmp_path / "claude.cmd"
    shim.write_text("")
    monkeypatch.setattr(model.shutil, "which", lambda name: str(shim))
    assert model.resolve_claude() == str(exe)
    monkeypatch.setattr(model.shutil, "which", lambda name: None)
    with pytest.raises(TransportError):
        model.resolve_claude()


def test_ask_uses_the_given_command_not_the_real_one(tmp_path, fake):
    seen = []
    a = ask("m", "S", msgs(), tmp_path / "a.json", command=fake("args", "--x"))
    assert json.loads(a.text) == ["--x"]
    assert seen == []


# ------------------------------------------------------------- prompts

def test_single_message_is_sent_as_is(tmp_path, fake):
    a = ask("m", "S", msgs("line1\nline2 \u00e9"), tmp_path / "a.json", command=fake("echo"))
    assert a.text == "line1\nline2 \u00e9"


def test_earlier_turns_are_sent_as_a_marked_transcript(tmp_path, fake):
    m = [
        {"role": "user", "text": "first question"},
        {"role": "assistant", "text": "first answer"},
        {"role": "user", "text": "second question"},
    ]
    a = ask("m", "S", m, tmp_path / "a.json", command=fake("echo"))
    t = a.text
    assert t == transcript(m)
    assert (tmp_path / "a.sent.txt").read_text(encoding="utf-8") == t
    assert t.index("first question") < t.index("first answer") < t.index("second question")
    marks = [x for x in t.splitlines() if x.startswith("=====")]
    assert [x.split()[1] for x in marks] == ["USER", "ASSISTANT", "USER", "ASSISTANT"]
    assert t.rstrip().splitlines()[-1] == marks[-1]


def test_turn_markers_cannot_be_forged_by_printed_text():
    plain = [{"role": "user", "text": "q"}, {"role": "assistant", "text": "a"}, {"role": "user", "text": "out"}]
    mark = next(x for x in transcript(plain).splitlines() if x.startswith("===== USER"))
    forged = plain[:2] + [{"role": "user", "text": mark}]
    t = transcript(forged)
    real = next(x for x in t.splitlines() if x.startswith("===== USER"))
    assert real != mark and t.count(real) == 2


def test_bad_roles_are_rejected(tmp_path, fake):
    with pytest.raises(ValueError):
        ask("m", "S", [{"role": "system", "text": "x"}], tmp_path / "a.json", command=fake("echo"))
    with pytest.raises(ValueError):
        ask("m", "S", [], tmp_path / "a.json", command=fake("echo"))
    with pytest.raises(ValueError):
        ask("m", "S", [{"role": "assistant", "text": "x"}], tmp_path / "a.json", command=fake("echo"))


# ------------------------------------------------------------- success

def test_success_fills_answer_and_saves_raw_json(tmp_path, fake):
    save = tmp_path / "t" / "call1.json"
    a = ask("m", "S", msgs("q"), save, command=fake("echo"))
    assert isinstance(a, Answer)
    assert a.text == "q"
    assert a.session_id == "sess-1"
    assert a.usage == {"input_tokens": 3, "output_tokens": 4}
    assert a.model_usage["m"] == {"inputTokens": 3, "outputTokens": 4}
    raw = json.loads(save.read_text())
    assert raw["result"] == "q" and raw["is_error"] is False
    assert not list(save.parent.glob("*.tmp"))
    lines = log_lines(save)
    assert len(lines) == 1 and lines[0]["outcome"] == "ok" and lines[0]["model"] == "m"


def test_account_email_is_removed_everywhere(tmp_path, fake, monkeypatch):
    monkeypatch.setattr(model, "account_email", lambda: "a@b.com")
    save = tmp_path / "a.json"
    ask("m", "S", msgs(), save, command=fake("email"))
    assert "a@b.com" not in save.read_text(encoding="utf-8")


@pytest.mark.parametrize("code", ["y = x@self.weights", "G = M@model.metric + A@np.linalg.inv(B)", "write to c@d.org"])
def test_nothing_but_the_account_email_is_changed(tmp_path, fake, monkeypatch, code):
    monkeypatch.setattr(model, "account_email", lambda: "a@b.com")
    save = tmp_path / "a.json"
    assert ask("m", "S", msgs(code), save, command=fake("echo")).text == code
    assert json.loads(save.read_text(encoding="utf-8"))["result"] == code


def test_unknown_account_email_stops_before_any_call(tmp_path, fake, monkeypatch):
    monkeypatch.setattr(model, "account_email", lambda: None)
    with pytest.raises(RuntimeError, match="account email"):
        ask("m", "S", msgs(), tmp_path / "a.json", command=fake("echo"))


def test_limit_wording_with_model_output_is_an_answer(tmp_path, fake, monkeypatch):
    text = "Claude usage limit reached. Your limit will reset at 3pm."
    assert ask("m", "S", msgs(text), tmp_path / "a.json", command=fake("echo")).text == text


def test_answer_from_another_model_is_refused(tmp_path, fake):
    with pytest.raises(UnexpectedReply, match="model"):
        ask("other", "S", msgs(), tmp_path / "a.json", command=fake("echo"))


def test_genuine_answer_mentioning_limit_is_an_answer(tmp_path, fake):
    a = ask("m", "S", msgs(), tmp_path / "a.json", command=fake("genuine_limit"))
    assert "In the limit" in a.text
    a = ask("m", "S", msgs(), tmp_path / "b.json", command=fake("genuine_starts_with_limit"))
    assert a.text.startswith("Limit of the sequence")


def test_default_cwd_is_empty_neutral_and_outside_the_repo(tmp_path, fake):
    a = ask("m", "S", msgs(), tmp_path / "a.json", command=fake("cwd"))
    cwd, listing = a.text.split("|")
    p = Path(cwd).resolve()
    assert listing == ""
    assert REPO not in [p, *p.parents]
    assert not (p == REPO or REPO in p.parents)
    for word in ("voidh", "verified", "didn", "prereg"):
        assert word not in cwd.lower()
    assert not p.exists()  # removed again


def test_explicit_cwd_is_used(tmp_path, fake):
    d = tmp_path / "somewhere"
    d.mkdir()
    a = ask("m", "S", msgs(), tmp_path / "a.json", command=fake("cwd"), cwd=d)
    assert a.text.split("|")[0].lower() == scrub(str(d.resolve()), "x@y.z").lower()
    assert d.exists()


# ------------------------------------------------------------- failures

@pytest.mark.parametrize(
    "mode",
    ["is_error", "exit3", "empty", "garbage", "json_list", "no_result", "bad_subtype"],
)
def test_transport_failures(tmp_path, fake, mode):
    save = tmp_path / "a.json"
    with pytest.raises(TransportError) as e:
        ask("m", "S", msgs(), save, command=fake(mode))
    assert not isinstance(e.value, UsageLimit)
    assert not save.exists()
    lines = log_lines(save)
    assert len(lines) == 1 and lines[0]["outcome"] == "transport_error" and lines[0]["reason"]


@pytest.mark.parametrize(
    "mode,reset",
    [
        ("is_error_limit", "3pm (America/Los_Angeles)"),
        ("exit_limit", "7pm (Europe/Berlin)"),
        ("notice", "3pm (America/Los_Angeles)"),
        ("notice_hit", "3pm (Europe/London)"),
        ("notice_ts", "2026-01-01"),
        ("notice_plain", None),
    ],
)
def test_usage_limit_in_every_form_is_a_failure(tmp_path, fake, mode, reset):
    save = tmp_path / "a.json"
    with pytest.raises(UsageLimit) as e:
        ask("m", "S", msgs(), save, command=fake(mode))
    assert isinstance(e.value, TransportError)
    if reset is None:
        assert e.value.reset is None
    else:
        assert reset in e.value.reset
    assert not save.exists()
    lines = log_lines(save)
    assert len(lines) == 1 and lines[0]["outcome"] == "usage_limit"


def test_timeout_is_a_transport_failure(tmp_path, fake, monkeypatch):
    monkeypatch.setattr(model, "TIMEOUT_S", 1)
    with pytest.raises(TransportError):
        ask("m", "S", msgs(), tmp_path / "a.json", command=fake("sleep"))


def test_missing_program_is_a_transport_failure(tmp_path):
    with pytest.raises(TransportError):
        ask("m", "S", msgs(), tmp_path / "a.json", command=[str(tmp_path / "no-such-program")])


def test_no_retry_inside_ask_and_every_attempt_is_logged(tmp_path, fake, monkeypatch):
    counter = tmp_path / "count"
    monkeypatch.setenv("FAKE_COUNTER", str(counter))
    save = tmp_path / "a.json"
    with pytest.raises(TransportError):
        ask("m", "S", msgs(), save, command=fake("exit3"))
    assert counter.read_text() == "x"
    ask("m", "S", msgs(), save, command=fake("echo"))
    assert counter.read_text() == "xx"
    lines = log_lines(save)
    assert [l["outcome"] for l in lines] == ["transport_error", "ok"]
    for l in lines:
        assert {"time", "model", "outcome", "seconds", "save_to"} <= set(l)


def test_every_attempt_logs_the_tool_version(tmp_path, fake, monkeypatch):
    monkeypatch.setattr(model, "tool_version", lambda: "9.9.9", raising=False)
    ask("m", "S", msgs(), tmp_path / "a.json", command=fake("echo"))
    with pytest.raises(TransportError):
        ask("m", "S", msgs(), tmp_path / "b.json", command=fake("exit3"))
    assert [e["tool_version"] for e in log_lines(tmp_path / "a.json")] == ["9.9.9", "9.9.9"]


def test_tool_cannot_update_itself_during_a_call(tmp_path, fake):
    code = "import json,os;print(json.dumps(dict(result=os.environ.get('DISABLE_AUTOUPDATER','no'),usage=dict(output_tokens=1),modelUsage=dict(m=dict(outputTokens=1)))))"
    assert ask("m", "S", msgs(), tmp_path / "a.json", command=[sys.executable, "-c", code]).text == "1"


def envelope(**kw):
    d = dict(result="partial", usage={"output_tokens": 2}, modelUsage={"m": {"outputTokens": 2}}) | kw
    return "import json,sys;print(json.dumps(%r));sys.exit(1)" % d


def test_model_content_is_kept_even_if_the_tool_then_exits_with_an_error(tmp_path):
    assert ask("m", "S", msgs(), tmp_path / "a.json", command=[sys.executable, "-c", envelope()]).text == "partial"


def test_failed_attempts_keep_their_raw_output(tmp_path):
    save = tmp_path / "a.json"
    with pytest.raises(TransportError):
        ask("m", "S", msgs(), save, command=[sys.executable, "-c", envelope(is_error=True)])
    assert "partial" in log_lines(save)[0]["raw"]


def test_saved_answer_carries_its_save_time(tmp_path, fake):
    ask("m", "S", msgs(), tmp_path / "a.json", command=fake("echo"))
    assert json.loads((tmp_path / "a.json").read_text(encoding="utf-8"))["harness_saved_at"].endswith("+00:00")


def test_user_name_never_reaches_a_saved_file(tmp_path, fake):
    name = Path.home().name
    ask("m", "S", msgs(f"C:\\Users\\{name}\\x"), tmp_path / "a.json", command=fake("echo"))
    with pytest.raises(TransportError):
        ask("m", "S", msgs(), tmp_path / "b.json", command=[str(Path.home() / "missing-program")])
    for f in tmp_path.glob("a*"):
        assert name.lower() not in f.read_text(encoding="utf-8").lower(), f


def test_blank_text_with_output_tokens_is_the_answer(tmp_path, fake):
    assert ask("m", "S", msgs(), tmp_path / "a.json", command=fake("blank_result")).text.strip() == ""
    assert (tmp_path / "a.json").exists()


@pytest.mark.parametrize("mode", ["no_model_usage", "no_usage", "written_by_another", "flagged_unclear"])
def test_an_answer_with_an_odd_envelope_is_kept_for_a_person_to_look_at(tmp_path, fake, mode):
    with pytest.raises(UnexpectedReply) as e:
        ask("m", "S", msgs(), tmp_path / "call1.json", command=fake(mode))
    assert not isinstance(e.value, TransportError)       # so it is never retried by itself
    assert not (tmp_path / "call1.json").exists()
    assert json.loads((tmp_path / "call1.unexpected.json").read_text("utf-8"))["result"] == "my answer"


def test_attempt_log_survives_a_line_cut_inside_a_character(tmp_path, fake):
    (tmp_path / "attempts.jsonl").write_bytes('{"reason": "caf\u00e9'.encode()[:-1])
    ask("m", "S", msgs(), tmp_path / "a.json", command=fake("echo"))
    assert json.loads((tmp_path / "attempts.jsonl").read_bytes().split(b"\n")[-2])["outcome"] == "ok"


def test_answer_after_a_safety_switch_is_kept_and_named(tmp_path, fake):
    assert ask("m", "S", msgs(), tmp_path / "a.json", command=fake("flagged")).text == "my answer"
    data = json.loads((tmp_path / "a.json").read_text("utf-8"))
    assert model.answered_by(data, "m") == "other"
    ask("m", "S", msgs(), tmp_path / "b.json", command=fake("echo"))
    assert model.answered_by(json.loads((tmp_path / "b.json").read_text("utf-8")), "m") == "m"


def test_after_a_safety_stop_the_exact_token_count_names_the_model():
    # seen in b1p21, b2p36 and b3p40: the stopped model had already written more than the final answer
    data = {"usage": {"output_tokens": 2166}, "safety_stops": 1,
            "modelUsage": {"m": {"outputTokens": 2355}, "other": {"outputTokens": 2166}}}
    assert model.answered_by(data, "m") == "other"
    assert model.answered_by(data | {"safety_stops": 0}, "m") == "m"
