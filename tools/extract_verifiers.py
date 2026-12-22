"""Copy the frozen verifier cells out of a clone of the repository of problems.

Usage: python tools/extract_verifiers.py CLONE_DIR

Each cell source is written unchanged to third_party/alphaevolve/<problem_id>.py.
The clone must be at the commit named in prereg/repository_verifiers.json, and each
cell's SHA-256 must equal the frozen cell_sha256, otherwise nothing is kept.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTICE = """# Notice

The files in this folder are verification code copied, unchanged, from
https://github.com/google-deepmind/alphaevolve_repository_of_problems at commit `{commit}`.
Each file is the source of one notebook cell, written by `tools/extract_verifiers.py`, which refuses
to write a cell whose SHA-256 differs from `prereg/repository_verifiers.json`.

| File | Notebook (in the repository) | Cell index | SHA-256 of the cell source |
|---|---|---|---|
{rows}

Licence: the software is Apache-2.0 (the `LICENSE` file here is the repository's copy). The repository's
other materials are CC-BY 4.0. Credit: Georgiev, Gomez-Serrano, Tao and Wagner, "Mathematical exploration
and discovery at scale", arXiv:2511.02864, and the repository above.
"""


def main(clone: Path) -> None:
    frozen = json.loads((ROOT / "prereg" / "repository_verifiers.json").read_text("utf-8"))
    head = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True,
                          text=True, check=True).stdout.strip()
    if head != frozen["source_commit"]:
        sys.exit(f"clone is at {head}, expected {frozen['source_commit']}")
    out = ROOT / "third_party" / "alphaevolve"
    out.mkdir(parents=True, exist_ok=True)
    for pid, v in frozen["verifiers"].items():
        nb = json.loads((clone / v["notebook"]).read_text("utf-8"))
        src = "".join(nb["cells"][v["cell_index"]]["source"])
        digest = hashlib.sha256(src.encode("utf-8")).hexdigest()
        if digest != v["cell_sha256"]:
            sys.exit(f"{pid}: cell sha256 {digest} != frozen {v['cell_sha256']}")
        with open(out / f"{pid}.py", "w", encoding="utf-8", newline="") as f:
            f.write(src)
        print(pid, digest)
    (out / "LICENSE").write_bytes((clone / "LICENSE").read_bytes())
    rows = "\n".join(f"| `{pid}.py` | `{v['notebook']}` | {v['cell_index']} | `{v['cell_sha256']}` |"
                     for pid, v in frozen["verifiers"].items())
    (out / "NOTICE.md").write_text(NOTICE.format(commit=frozen["source_commit"], rows=rows), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
