"""Sumber data lowongan. Modifikasi `base` + tambahkan sumber baru di sini.

Semua sumber publik yang dipakai tidak memerlukan API key:
  - Remotive     : lowongan remote global
  - Arbeitnow    : lowongan Eropa (banyak entry-level & remote)

Dengan urllib dari standard library, tidak butuh `requests`.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Iterator

from ..models import Job

USER_AGENT = "JobRadar/0.1 (pelajar SMK Teknik Mesin; mencari kerja yang sah)"


def _get_json(url: str, timeout: int = 25) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        raw = resp.read().decode("utf-8", "replace")
    return json.loads(raw)


# ---------------------------------------------------------------------
class Source:
    """Dasar pembangun sumber lowongan."""

    name = "unnamed"

    def search(self, query: str = "", limit: int = 20) -> Iterator[Job]:  # pragma: no cover
        raise NotImplementedError


class Remotive(Source):
    """Remotive — papan lowongan remote yang kuratorinya ketat (serius)."""

    name = "remotive"
    BASE = "https://remotive.com/api/remote-jobs"

    def search(self, query: str = "", limit: int = 20) -> Iterator[Job]:
        params = {"limit": str(max(1, min(limit * 3, 100)))}
        if query:
            params["search"] = query
        data = _get_json(f"{self.BASE}?{urllib.parse.urlencode(params)}")
        for raw in data.get("jobs", []):
            yield Job(
                source=self.name,
                title=raw.get("title", ""),
                company=raw.get("company_name", ""),
                url=raw.get("url", ""),
                location=raw.get("candidate_required_location", "") or "Remote",
                remote=True,
                tags=[t for t in (raw.get("tags") or []) if isinstance(t, str)],
                salary=raw.get("salary") or "",
                description=raw.get("description") or "",
                category=raw.get("category") or "",
                published_at=_parse_date(raw.get("publication_date")),
            )


class Arbeitnow(Source):
    """Arbeitnow — lowongan Eropa, sebagian besar tidak butuh remote."""

    name = "arbeitnow"
    BASE = "https://www.arbeitnow.com/api/job-board-api"

    def search(self, query: str = "", limit: int = 20) -> Iterator[Job]:
        data = _get_json(self.BASE)
        q = (query or "").strip().lower()
        rows = data.get("data", [])
        for raw in rows:
            if q:
                hay = f"{raw.get('title', '')} {raw.get('company_name', '')} {' '.join(raw.get('tags') or [])}".lower()
                if q not in hay:
                    continue
            yield Job(
                source=self.name,
                title=raw.get("title", ""),
                company=raw.get("company_name", ""),
                url=raw.get("url", ""),
                location=raw.get("location", "") or "Eropa",
                remote=bool(raw.get("remote")),
                tags=[t for t in (raw.get("tags") or []) if isinstance(t, str)],
                salary="",
                description=raw.get("description") or "",
                published_at=_parse_epoch(raw.get("created_at")),
            )


SOURCES: dict[str, type[Source]] = {"remotive": Remotive, "arbeitnow": Arbeitnow}


def get_source(name: str) -> Source:
    if name not in SOURCES:
        raise KeyError(f"Sumber '{name}' tidak dikenal. Pilihan: {', '.join(SOURCES)}")
    return SOURCES[name]()


def _parse_date(value) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _parse_epoch(value) -> datetime | None:
    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc)
    except (TypeError, ValueError):
        return None