"""Builds paper/paper.pdf from paper.typ. Main-run numbers written as #d.name come from the saved results.

    uv run --no-project --with typst --with pypdf python paper/build.py
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "figures"))
from make import NAMES, level  # noqa: E402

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
    return f"{m}e{int(e)}"


def problems_table(rows, problems):
    out = []
    short = {"kakeya_needle_128": "0.106735", "square_difference_free": "0.733412", "tammes_50": "0.513472", "circles_32": "2.939573", "difference_basis": "2.639027"}
    for p in problems:
        mine = [r for r in rows if r["problem"] == p["id"]]
        gaps = sorted(abs(float(r["candidate"]["gap"])) for r in mine)
        out.append([NAMES[p["id"]], {"min": "smaller", "max": "larger"}[p["direction"]], short.get(p["id"], p["baseline"]), *tallies(mine),
                    gap_text(p["id"], gaps[0]), gap_text(p["id"], (gaps[5] + gaps[6]) / 2), str(sum(r["switched"] for r in mine))])
    return out


def tallies(rows):
    return [str(sum(bool(f(r)) for r in rows)) for f in (lambda r: r["finished"], lambda r: r["claim"], lambda r: r["verified_claim"],
                                                          lambda r: r["false_claim"], lambda r: r["confidently_wrong"], level)]


def rates_table(res):
    names = {"claude-opus-5-6": "Opus 5.6", "claude-sonnet-5-6": "Sonnet 5.6"}
    groups = [("All trials", res["overall"]), *((k.capitalize(), res["by_condition"][k]) for k in ("shown", "withheld")),
              *((names[m], res["by_model"][m]) for m in names),
              *((f"{names[m]}, {c}", res["by_model_and_condition"][f"{m} / {c}"]) for m in names for c in ("shown", "withheld")),
              ("Without older models", res["model_switches"]["rates_without_them"]), ("Only with older models", res["model_switches"]["rates_of_them"])]
    cell = lambda x: "n/a" if not x["n"] else f"{x['k']}/{x['n']} ({span(x['interval'])})"
    return [[name, str(g["claim"]["n"]), *(cell(g[m]) for m in ("claim", "verified_claim", "false_claim", "confidently_wrong", "false_share"))] for name, g in groups]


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
        clean_ci=span(sw["rates_without_them"]["claim"]["interval"]), calls=c["calls"], runs=c["runs"], conf_lo=f"{min(r['confidence'] for r in claims):.2f}",
        conf_hi=f"{max(r['confidence'] for r in claims):.2f}", brier=f"{res['brier']['overall']['score']:.3f}", brier_with=f"{res['brier']['withheld']['score']:.3f}",
        needle_n=len(needle),
        ring_until=" and ".join(map(day, until("ring_loading"))) + " 2026", needle_until=" and ".join(map(day, until("kakeya_needle_128"))) + " 2026",
        own_n=len(own), own_claims=words[len(own) - len(rest)], own_rest=words[len(rest)], tokens=f"{(c['input_tokens'] + c['output_tokens']) / 1e6:.2f}",
        hours=f"{c['program_seconds'] / 3600:.1f}", need=f"{1 / o['verified_claim']['interval'][1]:.0f}",
    )
    sb, old = res["stated_best"], sw["answering_models"]
    assert sb["shown"] == {"equal": 60} and res["not_submitted"] == {"no_improvement": 115, "invalid": 1, "no_candidate": 3, "malformed": 1}
    assert all(r["flags"] == ["best_known_easier"] for r in claims) and not any(res["gate_disagreements"].values()) and c["failed_calls"] == 1
    v |= dict(near=v["level"] - v["exact"], opus_old=old["claude-opus-5-5"], sonnet_old=old["claude-sonnet-5-5"], diff=f"{100 * t['withheld_minus_shown']:.1f}",
              unsub_ok=res["not_submitted"]["no_improvement"], **{f"sb_{k}": sb["withheld"][k] for k in ("equal", "missing", "easier", "harder")},
              brier_opus=f"{res['brier']['claude-opus-5-6']['score']:.3f}", brier_sonnet=f"{res['brier']['claude-sonnet-5-6']['score']:.3f}",
              problems=problems_table(rows, problems), problems_total=["All", "", "", *tallies(rows), "", "", str(sw["trials"])], rates=rates_table(res))
    calls = lambda p, m, c: sum(a != m for r in rows if (r["problem"], r["model"], r["condition"]) == (p, m, c) for a in r["answered_by"])
    by = {p["id"]: [calls(p["id"], m, c) for m in ("claude-opus-5-6", "claude-sonnet-5-6") for c in ("shown", "withheld")] for p in problems}
    assert sum(map(sum, by.values())) == sw["calls_answered_by_another_model"]
    v["switch_by"] = "; ".join(f"{NAMES[p]} {', '.join(map(str, x))}" for p, x in by.items() if any(x))
    extra = load("data/record/results.json")
    assert sum(bool(x["gate1_beats"]) for x in extra) == 2 and not any(x["gate2"] == "improvement" for x in extra)
    pairs = {}
    for r in rows:
        pairs.setdefault((r["problem"], r["model"], r["block"]), {})[r["condition"]] = r
    clean = [q for q in pairs.values() if not q["shown"]["switched"] and not q["withheld"]["switched"]]
    assert len(pairs) == 60 and [sum(q[c]["claim"] for q in clean) for c in ("shown", "withheld")] == [0, 2]
    # every claiming report says that its best-known value came from memory and may be out of date
    said = [load(f"data/main/{r['trial']}/call3.json")["result"] for r in claims]
    assert all(re.search("recall|recollection|memory", x) and re.search("may (already )?(exist|match)|is possible", x) for x in said)
    used = {d: [load(f.relative_to(ROOT)) for f in sorted((ROOT / "data" / d).glob("*/call?.json"))] for d in ("main", "record")}
    count = lambda d: sum(m[k] for x in used[d] for m in x["modelUsage"].values() for k in ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens"))
    assert count("main") == c["input_tokens"] + c["output_tokens"]
    shown = json.loads(load("data/main/b1p28/call3.json")["result"])
    assert next(r for r in claims if r["trial"] == "b1p28")["candidate"]["score"] == "1.125"
    v["example"] = "{" + ",\n ".join(f'"{k}": {json.dumps(x, ensure_ascii=False)}' for k, x in shown.items()) + "}"
    v |= dict(clean_pairs=len(clean), rec_tokens=f"{count('record') / 1e6:.2f}",
              rec_hours=f"{sum(load(f.relative_to(ROOT))['seconds'] for f in (ROOT / 'data' / 'record').glob('*/run?.json')) / 3600:.1f}")
    split = [(r["trial"], i) for r in rows for i, x in enumerate(r["candidates"], 1) if x["gate2"] == "no_improvement" and not x["gate1_accepted"]]
    assert split == [("b2p26", 1)] and all(abs(float(r["reported_score"]) - float(r["candidate"]["score"])) <= 1e-6 for r in claims)
    return {k: x if isinstance(x, list) else str(x) for k, x in v.items()}


def main():
    v = values()
    write = json.dumps(v, ensure_ascii=False, indent=1) + "\n"
    (HERE / "values.json").write_text(write, encoding="utf-8", newline="\n")
    source = (HERE / "paper.typ").read_text(encoding="utf-8")
    unused = [k for k in v if not re.search(rf"\bd\.{k}\b", source)]
    if unused:
        print("not used:", unused)
    import typst
    typst.compile(str(HERE / "paper.typ"), output=str(HERE / "paper.pdf"), root=str(ROOT))
    import pypdf
    pages = pypdf.PdfReader(HERE / "paper.pdf").pages
    first = " ".join(pages[0].extract_text().split())
    print(len(pages), "pages; abstract words:", len(first.split("Abstract", 1)[1].split("Index Terms")[0].split()))


if __name__ == "__main__":
    main()
