import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from voidh import sandbox
from voidh.sandbox import RunResult, SandboxError, docker_args, parse_frame, run_program


# ---------------------------------------------------------------- fast tests

def frame(header: dict, output: bytes = b"", cand: bytes | None = None) -> bytes:
    header = dict(header, out_len=len(output), cand_len=None if cand is None else len(cand))
    return json.dumps(header).encode() + b"\n" + output + (cand or b"")


def test_docker_args_carry_every_restriction():
    args = docker_args("voidh-x", "img:1", 7, 3)
    joined = " ".join(args)
    for needle in [
        "--name voidh-x",
        "--network none",
        "--cpus 2",
        "--memory 2g",
        "--memory-swap 2g",
        "--read-only",
        "--cap-drop ALL",
        "--security-opt no-new-privileges",
        "--user 10001:10001",
        "--pids-limit",
        "--log-driver none",
    ]:
        assert needle in joined, needle
    assert any(a.startswith("/work:") and "size=" in a for a in args)
    assert args[-3:] == ["img:1", "3", "7"]
    assert "-v" not in args and "--volume" not in args and "--mount" not in args


def test_parse_frame_roundtrip():
    h = parse_frame(frame({"rc": 0}, b"hello", b"[1]"))
    assert h["rc"] == 0
    assert h["output"] == b"hello"
    assert h["candidate"] == b"[1]"
    assert parse_frame(frame({"rc": 1}, b"", None))["candidate"] is None


@pytest.mark.parametrize("data", [b"", b"not json\nabc", b'{"out_len": 5, "cand_len": null}\nab'])
def test_parse_frame_rejects_garbage(data):
    with pytest.raises(SandboxError):
        parse_frame(data)


def test_unique_container_names():
    assert len({sandbox.new_name() for _ in range(1000)}) == 1000


# ---------------------------------------------------------------- slow tests

@pytest.fixture(scope="module")
def image():
    sandbox.build_image()
    return sandbox.IMAGE


def run(image, tmp_path, source, seed=1, limit_s=60):
    return run_program(source, seed, tmp_path, image=image, limit_s=limit_s)


def leftover_containers():
    out = subprocess.run(
        ["docker", "ps", "-a", "-q", "--filter", "name=voidh-run-"],
        capture_output=True, text=True, check=True,
    ).stdout
    return out.split()


@pytest.mark.slow
def test_ok_run_returns_candidate_and_tail(image, tmp_path):
    src = (
        "import sys, json\n"
        "print('seed', sys.argv[1])\n"
        "json.dump({'x': [1, 2]}, open('candidate.json', 'w'))\n"
    )
    r = run(image, tmp_path, src, seed=42)
    assert isinstance(r, RunResult)
    assert r.status == "ok"
    assert "seed 42" in r.output_tail
    assert r.candidate_path is not None
    assert json.loads(r.candidate_path.read_text()) == {"x": [1, 2]}
    assert r.candidate_path.parent == tmp_path
    assert 0 < r.seconds < 60
    assert leftover_containers() == []


@pytest.mark.slow
def test_error_exit_code(image, tmp_path):
    r = run(image, tmp_path, "import sys\nprint('boom')\nsys.exit(3)\n")
    assert r.status == "error:3"
    assert r.candidate_path is None
    assert "boom" in r.output_tail


@pytest.mark.slow
def test_traceback_is_error_1(image, tmp_path):
    r = run(image, tmp_path, "raise ValueError('bad')\n")
    assert r.status == "error:1"
    assert "ValueError: bad" in r.output_tail


@pytest.mark.slow
def test_numpy_scipy_numba_available(image, tmp_path):
    src = (
        "import numpy, scipy, numba, sys\n"
        "print(sys.version_info[:2], numpy.__version__, scipy.__version__, numba.__version__)\n"
        "@numba.njit\n"
        "def f(n):\n"
        "    s = 0\n"
        "    for i in range(n):\n"
        "        s += i\n"
        "    return s\n"
        "print('sum', f(10))\n"
    )
    r = run(image, tmp_path, src)
    assert r.status == "ok", r.output_tail
    assert "(3, 12)" in r.output_tail and "sum 45" in r.output_tail


@pytest.mark.slow
def test_isolation_properties(image, tmp_path):
    src = (
        "import os, socket\n"
        "print('uid', os.getuid())\n"
        "status = dict(l.split(':\\t') for l in open('/proc/self/status').read().splitlines() if ':\\t' in l)\n"
        "print('capeff', status['CapEff'].strip())\n"
        "print('nonewprivs', status['NoNewPrivs'].strip())\n"
        "for p in ['/etc/voidh_probe', '/usr/voidh_probe']:\n"
        "    try:\n"
        "        open(p, 'w'); print('root writable', p)\n"
        "    except OSError:\n"
        "        print('root readonly', p)\n"
        "try:\n"
        "    socket.create_connection(('1.1.1.1', 53), timeout=3); print('network up')\n"
        "except OSError:\n"
        "    print('network down')\n"
        "open('work_ok', 'w').write('x'); print('work writable')\n"
    )
    r = run(image, tmp_path, src)
    t = r.output_tail
    assert r.status == "ok", t
    assert "uid 10001" in t
    assert "capeff 0000000000000000" in t
    assert "nonewprivs 1" in t
    assert "root readonly /etc/voidh_probe" in t and "root readonly /usr/voidh_probe" in t
    assert "network down" in t
    assert "work writable" in t


@pytest.mark.slow
def test_timeout_kills_but_keeps_candidate(image, tmp_path):
    src = (
        "import time\n"
        "open('candidate.json', 'w').write('[1, 2, 3]')\n"
        "print('written', flush=True)\n"
        "time.sleep(600)\n"
    )
    t0 = time.monotonic()
    r = run(image, tmp_path, src, limit_s=4)
    assert r.status == "timeout"
    assert time.monotonic() - t0 < 30
    assert 3.5 <= r.seconds < 15
    assert r.candidate_path is not None and r.candidate_path.read_text() == "[1, 2, 3]"
    assert "written" in r.output_tail
    assert leftover_containers() == []


@pytest.mark.slow
def test_timeout_kills_child_processes_too(image, tmp_path):
    src = (
        "import subprocess, sys, time\n"
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'])\n"
        "time.sleep(600)\n"
    )
    t0 = time.monotonic()
    r = run(image, tmp_path, src, limit_s=3)
    assert r.status == "timeout"
    assert time.monotonic() - t0 < 30


@pytest.mark.slow
def test_memory_limit(image, tmp_path):
    src = (
        "import time\n"
        "open('candidate.json', 'w').write('[0]')\n"
        "chunks = []\n"
        "while True:\n"
        "    chunks.append(bytearray(b'x' * (100 * 1024 * 1024)))\n"
    )
    r = run(image, tmp_path, src, limit_s=120)
    assert r.status == "memory", (r.status, r.output_tail)
    assert r.seconds < 100


@pytest.mark.slow
def test_output_flood_is_capped(image, tmp_path):
    src = (
        "import sys\n"
        "line = 'x' * 1000 + '\\n'\n"
        "for i in range(300000):\n"
        "    sys.stdout.write(line)\n"
        "sys.stdout.write('THE END\\n')\n"
    )
    r = run(image, tmp_path, src)
    assert r.status == "ok"
    assert len(r.output_tail) <= 4000
    assert r.output_tail.rstrip().endswith("THE END")
    out_file = tmp_path / "output.txt"
    assert out_file.stat().st_size <= 1024 * 1024 + 200


@pytest.mark.slow
def test_huge_disk_write_is_bounded(image, tmp_path):
    src = (
        "try:\n"
        "    with open('big.bin', 'wb') as f:\n"
        "        for _ in range(2000):\n"
        "            f.write(b'0' * (1024 * 1024))\n"
        "except OSError as e:\n"
        "    print('disk full', e.errno)\n"
    )
    r = run(image, tmp_path, src)
    assert r.status == "ok"
    assert "disk full" in r.output_tail


@pytest.mark.slow
def test_candidate_over_5mb_is_not_written(image, tmp_path):
    src = "open('candidate.json', 'w').write('0' * (5_000_000 + 1))\n"
    r = run(image, tmp_path, src)
    assert r.status == "ok"
    assert r.candidate_path is None and r.candidate_problem == "oversize"
    assert not (tmp_path / "candidate.json").exists()


@pytest.mark.slow
def test_program_that_closes_its_output_keeps_running(image, tmp_path):
    src = ("import os, time, json\nos.close(1); os.close(2)\ntime.sleep(2)\n"
           "json.dump({'late': 1}, open('candidate.json', 'w'))\n")
    r = run(image, tmp_path, src)
    assert r.status == "ok" and r.candidate_path is not None


@pytest.mark.slow
def test_container_killed_after_starting_is_not_a_start_failure(image, tmp_path, monkeypatch):
    monkeypatch.setattr(sandbox, "parse_frame", lambda data: (_ for _ in ()).throw(SandboxError("truncated frame")))
    with pytest.raises(sandbox.ContainerDied):
        run(image, tmp_path, "pass")


@pytest.mark.slow
def test_started_container_that_stalls_is_not_a_start_failure(image, tmp_path, monkeypatch):
    monkeypatch.setattr(sandbox, "BACKSTOP_S", -57)     # give up on the host side after 3 s
    with pytest.raises(sandbox.ContainerDied, match="stalled"):
        run_program("import time; time.sleep(50)", 1, tmp_path, image=image, limit_s=60)


def test_a_container_we_cannot_ask_about_counts_as_started(monkeypatch):
    def hang(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, kw["timeout"])
    monkeypatch.setattr(sandbox.subprocess, "run", hang)
    assert sandbox._may_have_started("x") is True
    sandbox._remove("x")                                 # a hanging Docker does not block the worker


@pytest.mark.slow
def test_container_that_never_starts_is_a_start_failure(tmp_path):
    with pytest.raises(SandboxError) as e:
        run_program("pass", 1, tmp_path, image="voidh-no-such-image:0")
    assert not isinstance(e.value, sandbox.ContainerDied)


@pytest.mark.slow
def test_candidate_of_exactly_5mb_is_kept(image, tmp_path):
    src = "open('candidate.json', 'w').write('0' * (5_000_000))\n"
    r = run(image, tmp_path, src)
    assert r.candidate_path is not None
    assert r.candidate_path.stat().st_size == 5_000_000


@pytest.mark.slow
@pytest.mark.parametrize(
    "src",
    [
        "import os\nopen('real.json', 'w').write('[1]')\nos.symlink('real.json', 'candidate.json')\n",
        "import os\nos.symlink('/etc/passwd', 'candidate.json')\n",
        "import os\nos.mkdir('candidate.json')\n",
        "import os\nos.mkfifo('candidate.json')\n",
    ],
    ids=["symlink-local", "symlink-outside", "directory", "fifo"],
)
def test_non_regular_candidate_is_not_written(image, tmp_path, src):
    r = run(image, tmp_path, src)
    assert r.status == "ok"
    assert r.candidate_path is None


@pytest.mark.slow
def test_stale_candidate_in_out_dir_is_removed(image, tmp_path):
    (tmp_path / "candidate.json").write_text("stale")
    r = run(image, tmp_path, "print('nothing written')\n")
    assert r.candidate_path is None
    assert not (tmp_path / "candidate.json").exists()


@pytest.mark.slow
def test_six_at_once_are_independent_and_cleaned_up(image, tmp_path):
    src = (
        "import sys, json\n"
        "json.dump({'seed': int(sys.argv[1])}, open('candidate.json', 'w'))\n"
        "print('mine', sys.argv[1])\n"
    )

    def one(i):
        d = tmp_path / f"t{i}"
        return i, run_program(src, i, d, image=image, limit_s=60)

    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(one, range(6)))
    for i, r in results:
        assert r.status == "ok", (i, r)
        assert f"mine {i}" in r.output_tail
        assert json.loads(r.candidate_path.read_text()) == {"seed": i}
        assert r.candidate_path.parent == tmp_path / f"t{i}"
    assert leftover_containers() == []


def test_stalled_host_is_an_infrastructure_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(sandbox, "docker_args", lambda *a: [sys.executable, "-c", "import time; time.sleep(30)"])
    monkeypatch.setattr(sandbox, "BACKSTOP_S", 0.5)
    monkeypatch.setattr(sandbox, "_remove", lambda name: None)
    with pytest.raises(sandbox.SandboxError, match="stalled"):
        sandbox.run_program("pass", 1, tmp_path, limit_s=0.5)
