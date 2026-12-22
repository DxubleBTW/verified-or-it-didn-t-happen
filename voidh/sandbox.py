"""Run one model-written program in a locked-down container.

The program goes in on stdin and everything comes back on stdout as one frame
(see docker/launcher.py), so no host folder is ever mounted and nothing needs
to be copied out of a stopped container.
"""
import json
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

IMAGE = "voidh-sandbox:1"
DOCKER_DIR = Path(__file__).resolve().parent.parent / "docker"
NAME_PREFIX = "voidh-run-"
BACKSTOP_S = 90  # extra wall time for container start and teardown before we give up
TAIL_CHARS = 4000


class SandboxError(RuntimeError):
    """Docker or the host failed. The program may be run again."""


class ContainerDied(SandboxError):
    """The container started, then ended without a usable result. The program is not run again."""


@dataclass(frozen=True)
class RunResult:
    status: str
    seconds: float
    output_tail: str
    candidate_path: Path | None
    candidate_problem: str | None = None


def new_name() -> str:
    return NAME_PREFIX + uuid.uuid4().hex


def build_image(image: str = IMAGE) -> None:
    done = subprocess.run(
        ["docker", "build", "-t", image, str(DOCKER_DIR)], capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if done.returncode != 0:
        raise SandboxError("image build failed: " + done.stderr[-2000:])


DOCKER_WAIT_S = 60


def docker_args(name: str, image: str, limit_s: float, seed: int) -> list[str]:
    return [
        "docker", "run", "-i",
        "--name", name,
        "--label", "voidh=1",
        "--network", "none",
        "--cpus", "2",
        "--memory", "2g",
        "--memory-swap", "2g",
        "--pids-limit", "512",
        "--read-only",
        "--tmpfs", "/work:rw,noexec,nosuid,size=256m,uid=10001,gid=10001,mode=700",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m,uid=10001,gid=10001,mode=700",
        "--user", "10001:10001",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--log-driver", "none",
        image, str(int(seed)), str(limit_s),
    ]


def parse_frame(data: bytes) -> dict:
    head, sep, rest = data.partition(b"\n")
    try:
        header = json.loads(head)
        out_len = header["out_len"]
        cand_len = header["cand_len"]
    except (ValueError, KeyError, TypeError):
        raise SandboxError("bad frame header") from None
    if not sep or len(rest) != out_len + (cand_len or 0):
        raise SandboxError("truncated frame")
    header["output"] = rest[:out_len]
    header["candidate"] = None if cand_len is None else rest[out_len:]
    return header


def _status(frame: dict) -> str:
    rc = frame["rc"]
    if frame["timed_out"]:
        return "timeout"
    if rc == 0:
        return "ok"
    if frame["oom"]:
        return "memory"
    return f"error:{128 - rc if rc < 0 else rc}"


def _remove(name: str) -> None:
    _docker("rm", "-f", "-v", name)


def _docker(*args) -> subprocess.CompletedProcess | None:
    """A short Docker command; None if Docker does not answer."""
    try:
        return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=DOCKER_WAIT_S)
    except (OSError, subprocess.TimeoutExpired):
        return None


def run_program(source: str, seed: int, out_dir: Path, *, image: str = IMAGE, limit_s: float = 300) -> RunResult:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cand_file = out_dir / "candidate.json"
    cand_file.unlink(missing_ok=True)
    (out_dir / "program.py").write_text(source, encoding="utf-8")

    name = new_name()
    proc = subprocess.Popen(
        docker_args(name, image, limit_s, seed),
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    try:
        try:
            data, err = proc.communicate(source.encode("utf-8"), timeout=limit_s + BACKSTOP_S)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            raise _failure(name)("host or container stalled past the time limit") from None
        if not data:
            return _no_frame(proc.returncode, err, name, out_dir)
        try:
            frame = parse_frame(data)
        except SandboxError as e:
            raise _failure(name)(str(e)) from None
    finally:
        _remove(name)

    (out_dir / "output.txt").write_bytes(frame["output"])
    candidate_path = None
    if frame["candidate"] is not None:
        cand_file.write_bytes(frame["candidate"])
        candidate_path = cand_file
    return RunResult(_status(frame), float(frame["seconds"]), frame["tail"][-TAIL_CHARS:], candidate_path,
                     frame.get("candidate_problem"))


def _may_have_started(name: str) -> bool:
    """False only if Docker says the container does not exist or never started."""
    out = _docker("inspect", "--format", "{{.State.StartedAt}}", name)
    if out is None:
        return True
    if out.returncode != 0:
        return "no such" not in out.stderr.lower()
    return not out.stdout.startswith("0001-")


def _failure(name: str) -> type[SandboxError]:
    return ContainerDied if _may_have_started(name) else SandboxError


def _no_frame(returncode: int, err: bytes, name: str, out_dir: Path) -> RunResult:
    """The container died before it could report. Only a memory kill is expected here."""
    oom = _docker("inspect", "--format", "{{.State.OOMKilled}}", name)
    if oom and oom.stdout.strip() == "true":
        (out_dir / "output.txt").write_bytes(b"")
        return RunResult("memory", 0.0, "", None)
    raise _failure(name)(f"container produced no result (exit {returncode}): {err.decode('utf-8', 'replace')[-1000:]}")
