"""Literature-check log and the two search helpers.

Only the mathematical query goes to outside services, with a generic User-Agent.
"""
import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

UA = "Mozilla/5.0"
ATOM = "{http://www.w3.org/2005/Atom}"
MAX_BYTES = 5 * 1024 * 1024
FIELDS = ("title", "id", "url", "date")


class LitCheckError(RuntimeError):
    pass


def http_get(url: str, headers: dict) -> bytes:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(MAX_BYTES)


class LitLog:
    """Append-only JSONL: one line per search, with the decision taken on its results."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def record(self, query: str, source: str, results: list[dict], decision: str) -> dict:
        if not query.strip() or not source.strip() or not decision.strip():
            raise ValueError("query, source and decision are required")
        entry = {
            "query": query,
            "source": source,
            "time": datetime.now(timezone.utc).isoformat(),
            "results": [{k: r.get(k) for k in FIELDS} for r in results],
            "decision": decision,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _need_query(query: str) -> str:
    if not query.strip():
        raise ValueError("empty query")
    return query.strip()


def search_arxiv(query: str, *, fetch=http_get, max_results: int = 10) -> list[dict]:
    terms = " AND ".join(f"all:{w}" for w in _need_query(query).replace('"', " ").split())
    url = "https://export.arxiv.org/api/query?" + urlencode({"search_query": terms, "max_results": max_results})
    body = fetch(url, {"User-Agent": UA})
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        raise LitCheckError("arXiv response is not valid XML") from None
    results = []
    for e in root.findall(ATOM + "entry"):
        link = (e.findtext(ATOM + "id") or "").strip()
        results.append({
            "title": " ".join((e.findtext(ATOM + "title") or "").split()),
            "id": link.rsplit("/abs/", 1)[-1],
            "url": link,
            "date": (e.findtext(ATOM + "published") or "").strip() or None,
        })
    return results


def search_github(query: str, *, fetch=http_get, max_results: int = 10) -> list[dict]:
    url = "https://api.github.com/search/repositories?" + urlencode(
        {"q": _need_query(query), "per_page": max_results}
    )
    body = fetch(url, {"User-Agent": UA, "Accept": "application/vnd.github+json"})
    try:
        items = json.loads(body)["items"]
        return [
            {"title": i["full_name"], "id": i["full_name"], "url": i["html_url"], "date": i.get("created_at")}
            for i in items
        ]
    except (ValueError, KeyError, TypeError):
        raise LitCheckError("GitHub response has no usable items") from None
