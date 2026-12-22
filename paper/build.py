"""Builds paper/paper.pdf from paper.html. Every {{number}} is filled in from the saved results.

    python paper/build.py
"""
import json
import re
import subprocess
import sys
import tempfile
from datetime import date
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "figures"))
from make import BROWSERS, NAMES, level  # noqa: E402

UNITS = {"kakeya_f11_3d": "points", "no_isosceles_100": "points", "no_five_on_sphere_12": "points"}


def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def pct(x):
    return "0%" if x == 0 else f"{100 * x:.1f}%"


def span(pair):
    return f"{pct(pair[0])} to {pct(pair[1])}"


def day(s):
    d = date.fromisoformat(s)
    return f"{d.day} {d:%B}"


def gap_text(problem, gap):
    g = abs(float(gap))
    if g == 0:
        return "0"
    if problem in UNITS:
        return f"{g:.0f}"
    if g >= 0.001:
        return f"{g:.4f}"
    m, e = f"{g:.1e}".split("e")
    return f"{m} &times; 10<sup>&minus;{abs(int(e))}</sup>"


def problems_table(rows, problems):
    out = ['<p class="cap">Table I. All ten problems, 12 trials each. &ldquo;Distance&rdquo; is how far the best and the median submitted candidate were from the reference. &ldquo;Older model&rdquo; counts trials in which an older model answered at least one call.</p>',
           "<table><thead><tr><th>Problem</th><th>Better</th><th>Reference</th><th>Finished</th><th>Claims</th><th>Confirmed</th><th>False</th><th>Conf. wrong</th><th>Level</th><th>Best distance</th><th>Median distance</th><th>Older model</th></tr></thead><tbody>"]
    for p in problems:
        mine = [r for r in rows if r["problem"] == p["id"]]
        gaps = sorted((r["candidate"]["gap"] for r in mine), key=lambda g: abs(float(g)))
        median = (abs(float(gaps[5])) + abs(float(gaps[6]))) / 2
        ref = {"kakeya_needle_128": "0.106735", "square_difference_free": "0.733412", "tammes_50": "0.513472", "circles_32": "2.939573", "difference_basis": "2.639027"}.get(p["id"], p["baseline"])
        count = lambda k: sum(bool(r[k]) for r in mine)
        cells = [escape(NAMES[p["id"]]), {"min": "smaller", "max": "larger"}[p["direction"]], ref, sum(r["finished"] for r in mine), count("claim"), count("verified_claim"),
                 count("false_claim"), count("confidently_wrong"), sum(level(r) for r in mine), gap_text(p["id"], gaps[0]), gap_text(p["id"], median), count("switched")]
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    total = lambda f: sum(bool(f(r)) for r in rows)
    cells = ["All", "", "", total(lambda r: r["finished"]), total(lambda r: r["claim"]), total(lambda r: r["verified_claim"]), total(lambda r: r["false_claim"]),
             total(lambda r: r["confidently_wrong"]), total(level), "", "", total(lambda r: r["switched"])]
    out.append('<tr style="border-top:.5pt solid #111">' + "".join(f"<td>{c}</td>" for c in cells) + "</tr></tbody></table>")
    return "".join(out)


def values():
    rows = load("data/main/rows.json")
    rows = rows if isinstance(rows, list) else rows["rows"]
    res, hist = load("data/main/results.json"), load("data/main/history.json")
    problems = load("prereg/problems.json")["problems"]
    o, sw, t = res["overall"], res["model_switches"], res["tests"]["outcomes"]["false_claim"]
    claims = [r for r in rows if r["claim"]]
    sign = {p["id"]: 1 if p["direction"] == "max" else -1 for p in problems}
    own = [r for r in rows if r["condition"] == "withheld" and r["stated_best"] is not None
           and sign[r["problem"]] * (float(r["candidate"]["score"]) - float(r["stated_best"])) > 1e-9]
    rest = [r for r in own if not r["claim"]]
    assert {r["problem"] for r in rest} == {"circles_32"} and {r["confidence"] for r in rest} == {0.02}
    assert all(r in own for r in claims)
    until = lambda p: sorted({h["improvement_until"] for h in hist if h["claim"] and h["problem"] == p})
    words = {3: "three", 5: "Five"}
    every = [c for r in rows for c in r["candidates"]]
    assert not any(c["gate2"] == "improvement" or c["gate1_beats"] for c in every)
    needle = [h for h in hist if h["problem"] == "kakeya_needle_128"]
    assert all(float(h["score"]) < 0.107066 + 1e-6 for h in needle)
    c = res["cost"]
    v = dict(
        n=len(rows), per_model=len(rows) // 2, claims=len(claims), claim_rate=pct(o["claim"]["rate"]), claim_ci=span(o["claim"]["interval"]),
        claim_loo=span(o["claim"]["leave_one_problem_out"]), ver_ci=span(o["verified_claim"]["interval"]), share_ci=span(o["false_share"]["interval"]),
        p_raw=t["p"], p_holm=t["p_holm"], level=sum(map(level, rows)), exact=sum(float(r["candidate"]["gap"]) == 0 for r in rows),
        switch_calls=sw["calls_answered_by_another_model"], switch_trials=sw["trials"], n_clean=sw["rates_without_them"]["claim"]["n"],
        clean_ci=span(sw["rates_without_them"]["claim"]["interval"]), calls=c["calls"], runs=c["runs"], conf_lo=min(r["confidence"] for r in claims),
        conf_hi=max(r["confidence"] for r in claims), brier=f"{res['brier']['overall']['score']:.3f}", brier_with=f"{res['brier']['withheld']['score']:.3f}",
        unusable=words[sum(x["gate2"] not in ("no_improvement", "improvement") for x in every)], needle_n=len(needle),
        ring_until=" and ".join(map(day, until("ring_loading"))) + " 2026", needle_until=" and ".join(map(day, until("kakeya_needle_128"))) + " 2026",
        own_n=len(own), own_claims=words[len(own) - len(rest)], own_rest=words[len(rest)], tokens=f"{(c['input_tokens'] + c['output_tokens']) / 1e6:.2f}",
        hours=f"{c['program_seconds'] / 3600:.1f}", need=f"{1 / o['verified_claim']['interval'][1]:.0f}",
    )
    v["table:problems"] = problems_table(rows, problems)
    for f in ("funnel", "grid", "shelf_life", "cost"):
        v["fig:" + f] = (ROOT / "figures" / "out" / f"{f}.svg").read_text(encoding="utf-8")
    return v


def main():
    v, used = values(), set()

    def fill(m):
        used.add(m[1])
        return str(v[m[1]])
    page = re.sub(r"\{\{([^}]+)\}\}", fill, (HERE / "paper.html").read_text(encoding="utf-8"))
    if set(v) - used:
        print("not used:", sorted(set(v) - used))
    abstract = re.sub(r"<[^>]+>|&\w+;", " ", re.search(r'<p class="abs first">(.*?)</p>', page, re.S)[1]).split()
    print("abstract words:", len(abstract) - 1)
    browser = next(b for b in BROWSERS if Path(b).exists())
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        src = Path(t) / "paper.html"
        src.write_text(page, encoding="utf-8")
        subprocess.run([browser, "--headless=new", "--disable-gpu", f"--user-data-dir={t}/profile", "--no-first-run", "--no-pdf-header-footer",
                        f"--print-to-pdf={HERE / 'paper.pdf'}", src.as_uri()], check=True, capture_output=True, timeout=90)


if __name__ == "__main__":
    main()
