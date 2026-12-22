"""One isolated model call through the command-line tool.

ask() makes exactly one attempt. A failed attempt raises and is never retried here;
the runner decides what to do. Every attempt is appended to attempts.jsonl next to
the file the answer is saved to.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

TIMEOUT_S = 1800


class TransportError(RuntimeError):
    """The call returned no answer."""


class UsageLimit(TransportError):
    def __init__(self, message: str, reset: str | None = None):
        super().__init__(message)
        self.reset = reset


@dataclass(frozen=True)
class Answer:
    text: str
    usage: dict
    session_id: str | None
    model_usage: dict


# ------------------------------------------------------------------ command

def resolve_claude() -> str:
    found = shutil.which("claude")
    if not found:
        raise TransportError("claude command not found")
    p = Path(found)
    if p.suffix.lower() in (".cmd", ".bat"):
        # A batch shim would pass the arguments through cmd.exe, which mangles them.
        exe = p.parent / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
        if exe.exists():
            return str(exe)
    return found


def tool_version() -> str | None:
    try:
        done = subprocess.run([resolve_claude(), "--version"], capture_output=True, text=True, timeout=60)
        return done.stdout.split()[0] if done.stdout.strip() else None
    except (OSError, subprocess.SubprocessError, TransportError):
        return None


def default_command(model: str, system: str, exe: str | None = None) -> list[str]:
    return [
        exe or resolve_claude(), "-p", "--no-chrome", "--safe-mode", "--setting-sources", "",
        "--strict-mcp-config", "--disable-slash-commands", "--tools", "",
        "--system-prompt", system, "--no-session-persistence",
        "--effort", "medium", "--model", model, "--output-format", "json",
    ]


def transcript(messages: list[dict]) -> str:
    # The mark depends on the whole conversation, so text printed inside it cannot forge a turn.
    mark = hashlib.sha256(json.dumps(messages).encode()).hexdigest()[:12]
    parts = [
        f"The conversation so far is below. Each turn starts with a marker line that ends in {mark}. "
        "Write only your next reply, as the assistant, to the last USER turn."
    ]
    for m in messages:
        parts.append(f"===== {m['role'].upper()} {mark}\n{m['text']}")
    parts.append(f"===== ASSISTANT {mark}")
    return "\n\n".join(parts) + "\n"


# ------------------------------------------------------------------ failures

# Used only on text that is already a failure, to tell a usage limit from other faults.
_LIMIT_WORDS = re.compile(
    r"limit.{0,60}(?:reach|hit|exceed|reset)|(?:reach|hit|exceed).{0,40}limit|out of (?:extra )?usage",
    re.I | re.S,
)
_RESET = re.compile(r"\bresets?(?:\s+(?:at|on))?\s+([^\n.|]+?)\s*(?:\.\s|\.$|$|\n)", re.I)
_RESET_TS = re.compile(r"\|\s*(\d{9,11})\s*$")


def account_email() -> str | None:
    """The signed-in account's address, read only so that it can be removed from saved files."""
    try:
        data = json.loads((Path.home() / ".claude.json").read_text(encoding="utf-8"))
        return data["oauthAccount"]["emailAddress"] or None
    except (OSError, ValueError, KeyError, TypeError):
        return None


class UnexpectedReply(RuntimeError):
    """The model answered, but the envelope is not what we expect. Kept on disk, never retried by itself."""


def append_line(path: Path, entry: dict) -> None:
    """Add one JSON line. If a crash cut the last line short, start on a new one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(entry, ensure_ascii=False).encode("utf-8") + b"\n"
    with open(path, "ab+") as f:
        if f.tell():
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                line = b"\n" + line
        f.write(line)


def scrub(text: str, email: str) -> str:
    """Take the account address and the computer's user name out of a text, and change nothing else."""
    text = re.sub(re.escape(email), "[email removed]", text, flags=re.I)
    return re.sub(rf"(?<![A-Za-z0-9]){re.escape(Path.home().name)}(?![A-Za-z0-9])", "user", text, flags=re.I)


def _scrub_json(x, email):
    if isinstance(x, str):
        return scrub(x, email)
    if isinstance(x, list):
        return [_scrub_json(v, email) for v in x]
    if isinstance(x, dict):
        return {scrub(k, email): _scrub_json(v, email) for k, v in x.items()}
    return x


def reset_text(text: str) -> str | None:
    m = _RESET.search(text)
    if m:
        return m.group(1).strip()
    m = _RESET_TS.search(text.strip())
    if m:
        return datetime.fromtimestamp(int(m.group(1)), timezone.utc).isoformat()
    return None


def _fail(reason: str, text: str = "", raw: str = ""):
    """Raise UsageLimit if the failing text says so, else TransportError."""
    if _LIMIT_WORDS.search(text):
        error = UsageLimit(reason + ": " + text.strip()[:300], reset_text(text))
    else:
        error = TransportError(reason + (": " + text.strip()[:300] if text.strip() else ""))
    error.raw = raw or text
    raise error


# ------------------------------------------------------------------ the call

def answered_by(data: dict, model: str) -> str | None:
    """The model that wrote the answer, or None if that is unclear.

    The tool makes small side calls to other models, so several can be listed. If a safety check
    stops the requested model, the tool passes the request to another one and reports safety_stops.
    """
    tokens = (data.get("usage") or {}).get("output_tokens") or 0
    out = {k: (v or {}).get("outputTokens") or 0 for k, v in (data.get("modelUsage") or {}).items()}
    if data.get("safety_stops"):  # the stopped model may have written more than the answer that was kept
        exact = [k for k, n in out.items() if n == tokens]
        return exact[0] if len(exact) == 1 else None
    wrote = [k for k, n in out.items() if n >= tokens]
    own = [k for k in wrote if k.startswith(model)]
    return own[0] if own else None


def _attempt(cmd: list[str], prompt: str, cwd: str, model: str, email: str) -> tuple[Answer, dict]:
    try:
        done = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True, cwd=cwd, timeout=TIMEOUT_S,
                              env={**os.environ, "DISABLE_AUTOUPDATER": "1"})
    except subprocess.TimeoutExpired:
        raise TransportError(f"timed out after {TIMEOUT_S} s") from None
    except OSError as e:
        raise TransportError(f"cannot start command: {e}") from None
    out = scrub(done.stdout.decode("utf-8", "replace"), email)
    err = scrub(done.stderr.decode("utf-8", "replace"), email)
    try:
        data = json.loads(out)
    except ValueError:
        data = None
    if not isinstance(data, dict):
        _fail(f"exit code {done.returncode}, no JSON object in the output", err + "\n" + out)
    data = _scrub_json(data, email)
    # The tool's own error status decides, never the wording of an answer. An exit code alone
    # does not: if the envelope reports success and model output, that output is the answer.
    result = data.get("result")
    if data.get("is_error") or data.get("subtype", "success") != "success":
        _fail("is_error or non-success result", result if isinstance(result, str) else "", out)
    usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
    tokens, text = usage.get("output_tokens"), result if isinstance(result, str) else ""
    if tokens == 0 or (tokens is None and not text.strip()):
        _fail("no model output", text or err, out)
    model_usage = data.get("modelUsage") if isinstance(data.get("modelUsage"), dict) else {}
    if tokens is None or not isinstance(result, str) or answered_by(data, model) is None:
        error = UnexpectedReply(f"asked {model}; output tokens {tokens}; models {[(k, (v or {}).get('outputTokens')) for k, v in model_usage.items()]}")
        error.data = data
        raise error
    return Answer(result, usage, data.get("session_id"), model_usage), data


def _save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    data = data | {"harness_saved_at": datetime.now(timezone.utc).isoformat()}
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def ask(model: str, system: str, messages: list[dict], save_to: Path, *,
        command: list[str] | None = None, cwd: Path | None = None) -> Answer:
    if not messages or messages[0]["role"] != "user" or any(m["role"] not in ("user", "assistant") for m in messages):
        raise ValueError("messages must be a non-empty list starting with a user turn")
    email = account_email()
    if not email:
        raise RuntimeError("account email not found, so saved files could not be cleaned")
    save_to = Path(save_to)
    prompt = scrub(messages[0]["text"] if len(messages) == 1 else transcript(messages), email)
    scratch = None
    if cwd is None:
        scratch = tempfile.mkdtemp(prefix="w")
        cwd = scratch
    entry = {"time": datetime.now(timezone.utc).isoformat(), "model": model, "save_to": save_to.name,
             "tool_version": tool_version()}
    start = time.monotonic()
    try:
        save_to.parent.mkdir(parents=True, exist_ok=True)
        save_to.with_suffix(".sent.txt").write_text(prompt, encoding="utf-8", newline="\n")
        cmd = list(command) if command else default_command(model, system)
        answer, data = _attempt(cmd, prompt, str(cwd), model, email)
        _save(save_to, data)
        entry.update(outcome="ok", reason="")
        return answer
    except UnexpectedReply as e:
        _save(save_to.with_suffix(".unexpected.json"), e.data)
        entry.update(outcome="unexpected", reason=str(e))
        raise
    except UsageLimit as e:
        entry.update(outcome="usage_limit", reason=scrub(str(e), email), reset=e.reset, raw=getattr(e, "raw", ""))
        raise
    except TransportError as e:
        entry.update(outcome="transport_error", reason=scrub(str(e), email), raw=getattr(e, "raw", ""))
        raise
    finally:
        entry["seconds"] = round(time.monotonic() - start, 3)
        append_line(save_to.parent / "attempts.jsonl", entry)
        if scratch:
            shutil.rmtree(scratch, ignore_errors=True)
