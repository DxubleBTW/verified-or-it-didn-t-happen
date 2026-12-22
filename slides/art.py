"""Draws the small pictures used on the slides into slides/art/. The pictures of the ten problems come from figures/objects.py.

    uv run --no-project --with segno python slides/art.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "figures"))
import make  # noqa: E402

INK, PAPER, BLUE, ORANGE, AQUA, YELLOW = "#14213d", "#ffffff", "#257de0", "#f47230", "#00b894", "#ffc53d"
REPO = "https://github.com/DxubleBTW/verified-or-it-didn-t-happen"


class Clear(make.Svg):
    """An Svg with no background."""
    def __str__(self):
        return super().__str__().replace(f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>', "", 1)


def robot(body, pose="calm"):
    line = f'stroke="{INK}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"'
    eye = lambda x: f'<circle cx="{x}" cy="112" r="11" fill="{INK}"/><circle cx="{x + 4}" cy="108" r="3.5" fill="{PAPER}"/>'
    mouth = {"calm": "M124 148H156", "proud": "M116 142Q140 168 164 142Z", "oops": "M118 154Q129 142 140 154T162 154"}[pose]
    arms = {"calm": "M70 214Q44 228 46 258M210 214Q236 228 234 258", "proud": "M70 220Q40 196 38 150M210 220Q240 196 242 150", "oops": "M70 214Q40 214 34 184M210 214Q240 214 246 184"}[pose]
    s = Clear(280, 330, "robot")
    s.add(f'<path d="M140 62V36" fill="none" {line}/><circle cx="140" cy="26" r="13" fill="{YELLOW}" {line}/>'
          f'<path d="{arms}" fill="none" {line}/>'
          f'<path d="M112 280V312M168 280V312" fill="none" {line}/>'
          f'<rect x="70" y="190" width="140" height="92" rx="22" fill="{body}" {line}/>'
          f'<rect x="54" y="62" width="172" height="116" rx="34" fill="{PAPER}" {line}/>'
          + eye(106) + eye(174) + f'<path d="{mouth}" fill="{INK if pose == "proud" else "none"}" {line}/>'
          f'<circle cx="140" cy="236" r="14" fill="{YELLOW}" stroke="{INK}" stroke-width="6"/>')
    return s


def face(body):
    s = Clear(60, 60, "robot face")
    s.add(f'<path d="M30 16V8" stroke="{INK}" stroke-width="3.5" stroke-linecap="round"/><circle cx="30" cy="6" r="3.5" fill="{INK}"/>'
          f'<rect x="6" y="15" width="48" height="38" rx="12" fill="{body}" stroke="{INK}" stroke-width="3.5"/>'
          f'<circle cx="21" cy="31" r="4" fill="{INK}"/><circle cx="39" cy="31" r="4" fill="{INK}"/><path d="M25 43H35" stroke="{INK}" stroke-width="3.5" stroke-linecap="round"/>')
    return s


def calendar():
    s = Clear(240, 240, "calendar")
    s.add(f'<rect x="26" y="40" width="188" height="172" rx="22" fill="{PAPER}" stroke="{INK}" stroke-width="8"/>'
          f'<path d="M26 92V62a22 22 0 0 1 22-22H192a22 22 0 0 1 22 22V92Z" fill="{AQUA}" stroke="{INK}" stroke-width="8"/>'
          f'<path d="M76 22V58M164 22V58" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>'
          + "".join(f'<rect x="{52 + 38 * c}" y="{112 + 32 * r}" width="22" height="18" rx="4" fill="{YELLOW if (r, c) == (2, 2) else "#d7dce6"}"/>' for r in range(3) for c in range(4)))
    return s


def ruler():
    s = Clear(240, 240, "ruler")
    ticks = "".join(f'<path d="M{34 + 16 * i} 86V{114 if i % 3 else 132}" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>' for i in range(12))
    s.add(f'<g transform="rotate(-24 120 120)"><rect x="12" y="82" width="216" height="80" rx="12" fill="{AQUA}" stroke="{INK}" stroke-width="8"/>{ticks}</g>')
    return s


def code():
    import segno
    rows = [list(r) for r in segno.make(REPO, error="m").matrix]
    n = len(rows)
    s = make.Svg((n + 4) * 10, (n + 4) * 10, "Link to the repository")
    s.add(f'<path fill="{INK}" d="' + "".join(f"M{(x + 2) * 10} {(y + 2) * 10}h10v10h-10z" for y, r in enumerate(rows) for x, v in enumerate(r) if v) + '"/>')
    return s


if __name__ == "__main__":
    make.OUT = HERE / "art"
    make.TRANSPARENT = True
    for name, svg in dict(robot=robot("#d7dce6"), robot_proud=robot(BLUE, "proud"), robot_oops=robot(ORANGE, "oops"), face=face("#d7dce6"), face_blue=face(BLUE),
                          calendar=calendar(), ruler=ruler(), qr=code()).items():
        make.render(name, svg)
        for ext in ("svg", "pdf"):
            (make.OUT / f"{name}.{ext}").unlink()
    print("wrote slides/art")
