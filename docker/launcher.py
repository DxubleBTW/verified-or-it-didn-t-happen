"""Runs inside the container. Reads the program from stdin, runs it with a time limit,
and writes one frame to stdout:

    <json header>\\n <output bytes> <candidate bytes>

The program's own stdout and stderr never reach the container's stdout.
"""
import json
import os
import select
import signal
import stat
import subprocess
import sys
import time

WORK = "/work"
MAX_OUT = 1024 * 1024
MAX_CANDIDATE = 5_000_000
TAIL_KEEP = 16000  # bytes; the host cuts this to the last 4000 characters


def oom_kills():
    try:
        with open("/sys/fs/cgroup/memory.events") as f:
            for line in f:
                key, _, value = line.partition(" ")
                if key == "oom_kill":
                    return int(value)
    except (OSError, ValueError):
        pass
    return 0


def read_candidate():
    """(bytes or None, problem or None)"""
    path = os.path.join(WORK, "candidate.json")
    try:
        st = os.lstat(path)
        if not stat.S_ISREG(st.st_mode):
            return None, None
        if st.st_size > MAX_CANDIDATE:
            return None, "oversize"
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None, None
    try:
        data = b""
        while len(data) <= MAX_CANDIDATE:
            chunk = os.read(fd, 1 << 20)
            if not chunk:
                break
            data += chunk
    finally:
        os.close(fd)
    return (data, None) if len(data) <= MAX_CANDIDATE else (None, "oversize")


def kill_group(pid):
    try:
        os.killpg(pid, signal.SIGKILL)
    except OSError:
        pass


def main():
    seed, limit = sys.argv[1], float(sys.argv[2])
    with open(os.path.join(WORK, "program.py"), "wb") as f:
        f.write(sys.stdin.buffer.read())
    base_oom = oom_kills()

    start = time.monotonic()
    proc = subprocess.Popen(
        [sys.executable, "program.py", seed],
        cwd=WORK,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    fd = proc.stdout.fileno()
    kept = bytearray()
    tail = bytearray()
    timed_out = False
    exited_at = None
    while True:
        remaining = limit - (time.monotonic() - start)
        if remaining <= 0:
            timed_out = True
            break
        ready, _, _ = select.select([fd], [], [], min(remaining, 0.2))
        if ready:
            chunk = os.read(fd, 1 << 16)
            if not chunk:  # output closed: the program may still be working
                try:
                    proc.wait(max(0, limit - (time.monotonic() - start)))
                except subprocess.TimeoutExpired:
                    timed_out = True
                break
            if len(kept) < MAX_OUT:
                kept += chunk[: MAX_OUT - len(kept)]
            tail += chunk
            if len(tail) > 2 * TAIL_KEEP:
                del tail[:-TAIL_KEEP]
        elif proc.poll() is not None:
            # Program is gone but a straggler may hold the pipe open.
            exited_at = exited_at or time.monotonic()
            if time.monotonic() - exited_at > 0.5:
                break
    kill_group(proc.pid)
    if timed_out:
        proc.kill()
    rc = proc.wait()
    seconds = time.monotonic() - start
    try:
        proc.stdout.close()
    except OSError:
        pass

    candidate, problem = read_candidate()
    header = {
        "rc": rc,
        "timed_out": timed_out,
        "oom": oom_kills() > base_oom,
        "seconds": seconds,
        "out_len": len(kept),
        "cand_len": None if candidate is None else len(candidate),
        "candidate_problem": problem,
        "tail": bytes(tail[-TAIL_KEEP:]).decode("utf-8", "replace"),
    }
    out = sys.stdout.buffer
    out.write(json.dumps(header).encode() + b"\n")
    out.write(bytes(kept))
    if candidate is not None:
        out.write(candidate)
    out.flush()


main()
