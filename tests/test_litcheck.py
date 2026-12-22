import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

import pytest

from voidh.litcheck import LitCheckError, LitLog, UA, search_arxiv, search_github

ATOM = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>ArXiv Query</title>
  <entry>
    <id>http://arxiv.org/abs/2511.02864v2</id>
    <published>2025-11-04T10:00:00Z</published>
    <title>Mathematical exploration
      and discovery at scale</title>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/1234.56789v1</id>
    <published>2020-01-02T00:00:00Z</published>
    <title>Second paper</title>
  </entry>
</feed>"""

GITHUB = json.dumps(
    {
        "total_count": 2,
        "items": [
            {"full_name": "a/kakeya", "html_url": "https://github.com/a/kakeya",
             "created_at": "2024-05-01T00:00:00Z", "pushed_at": "2025-01-01T00:00:00Z"},
            {"full_name": "b/other", "html_url": "https://github.com/b/other",
             "created_at": "2023-01-01T00:00:00Z", "pushed_at": None},
        ],
    }
).encode()


class Fetch:
    def __init__(self, body):
        self.body = body
        self.calls = []

    def __call__(self, url, headers):
        self.calls.append((url, dict(headers)))
        return self.body


# ------------------------------------------------------------------ log

def test_record_appends_one_json_line_with_all_fields(tmp_path):
    log = LitLog(tmp_path / "lit.jsonl")
    results = [{"title": "T", "id": "1", "url": "http://x", "date": "2020-01-01", "extra": "dropped"}]
    before = datetime.now(timezone.utc)
    log.record("kakeya finite field", "arxiv", results, "nothing better found")
    lines = (tmp_path / "lit.jsonl").read_text().splitlines()
    assert len(lines) == 1
    e = json.loads(lines[0])
    assert e["query"] == "kakeya finite field"
    assert e["source"] == "arxiv"
    assert e["decision"] == "nothing better found"
    assert e["results"] == [{"title": "T", "id": "1", "url": "http://x", "date": "2020-01-01"}]
    t = datetime.fromisoformat(e["time"])
    assert t.utcoffset() == timedelta(0)
    assert before - timedelta(seconds=1) <= t <= datetime.now(timezone.utc) + timedelta(seconds=1)


def test_log_is_append_only(tmp_path):
    p = tmp_path / "sub" / "lit.jsonl"
    p.parent.mkdir()
    p.write_text('{"old": 1}\n')
    log = LitLog(p)
    log.record("q1", "arxiv", [], "d1")
    log.record("q2", "github", [], "d2")
    lines = p.read_text().splitlines()
    assert lines[0] == '{"old": 1}'
    assert [json.loads(l)["query"] for l in lines[1:]] == ["q1", "q2"]
    assert [e["query"] for e in LitLog(p).entries()[1:]] == ["q1", "q2"]


def test_record_adds_missing_final_newline_and_creates_folder(tmp_path):
    p = tmp_path / "new" / "lit.jsonl"
    LitLog(p).record("q", "arxiv", [], "d")
    assert p.read_text().endswith("\n")


@pytest.mark.parametrize("bad", [("", "arxiv", "d"), ("q", "", "d"), ("q", "arxiv", ""), ("q", "arxiv", "  ")])
def test_record_requires_query_source_decision(tmp_path, bad):
    with pytest.raises(ValueError):
        LitLog(tmp_path / "l.jsonl").record(bad[0], bad[1], [], bad[2])
    assert not (tmp_path / "l.jsonl").exists()


# ------------------------------------------------------------------ arXiv

def test_arxiv_parses_entries():
    f = Fetch(ATOM)
    res = search_arxiv("Kakeya set finite field", fetch=f)
    assert res == [
        {"title": "Mathematical exploration and discovery at scale", "id": "2511.02864v2",
         "url": "http://arxiv.org/abs/2511.02864v2", "date": "2025-11-04T10:00:00Z"},
        {"title": "Second paper", "id": "1234.56789v1",
         "url": "http://arxiv.org/abs/1234.56789v1", "date": "2020-01-02T00:00:00Z"},
    ]


def test_arxiv_sends_only_the_query_and_a_generic_agent():
    f = Fetch(ATOM)
    search_arxiv('Kakeya "needle" 128 triangles', fetch=f, max_results=5)
    (url, headers), = f.calls
    u = urlparse(url)
    assert u.hostname == "export.arxiv.org" and u.path == "/api/query"
    q = parse_qs(u.query)
    assert set(q) == {"search_query", "max_results"}
    assert q["max_results"] == ["5"]
    for word in ("Kakeya", "needle", "128", "triangles"):
        assert word in q["search_query"][0]
    assert headers == {"User-Agent": UA}


def test_arxiv_bad_xml_is_an_error():
    with pytest.raises(LitCheckError):
        search_arxiv("q", fetch=Fetch(b"<html>not atom"))


def test_arxiv_empty_feed_is_no_results():
    assert search_arxiv("q", fetch=Fetch(b'<feed xmlns="http://www.w3.org/2005/Atom"></feed>')) == []


# ------------------------------------------------------------------ GitHub

def test_github_parses_items():
    f = Fetch(GITHUB)
    res = search_github("kakeya finite field", fetch=f)
    assert res == [
        {"title": "a/kakeya", "id": "a/kakeya", "url": "https://github.com/a/kakeya", "date": "2024-05-01T00:00:00Z"},
        {"title": "b/other", "id": "b/other", "url": "https://github.com/b/other", "date": "2023-01-01T00:00:00Z"},
    ]


def test_github_sends_only_the_query_and_a_generic_agent():
    f = Fetch(GITHUB)
    search_github("no isosceles triangle grid 100", fetch=f, max_results=7)
    (url, headers), = f.calls
    u = urlparse(url)
    assert u.hostname == "api.github.com" and u.path == "/search/repositories"
    q = parse_qs(u.query)
    assert set(q) == {"q", "per_page"}
    assert q["q"] == ["no isosceles triangle grid 100"]
    assert q["per_page"] == ["7"]
    assert set(headers) <= {"User-Agent", "Accept"}
    assert headers["User-Agent"] == UA


def test_github_bad_json_is_an_error():
    with pytest.raises(LitCheckError):
        search_github("q", fetch=Fetch(b"<html>"))
    with pytest.raises(LitCheckError):
        search_github("q", fetch=Fetch(b'{"message": "rate limited"}'))


def test_user_agent_is_generic():
    low = UA.lower()
    for word in ("voidh", "verified", "prereg", "@", "python", "http"):
        assert word not in low
    assert UA.startswith("Mozilla/5.0")


def test_empty_query_is_rejected_before_any_request():
    f = Fetch(ATOM)
    with pytest.raises(ValueError):
        search_arxiv("  ", fetch=f)
    with pytest.raises(ValueError):
        search_github("", fetch=f)
    assert f.calls == []
