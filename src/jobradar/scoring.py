"""Penilai kecocokan: seberapa cocok lowongan ini dengan profil Anda.

Skor 0-100 berdasar kata kunci (skill/role), bukan gaji.
Profil dibaca dari `profile.toml` — lihat contoh di akar repositori.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Any

from .models import Job

DEFAULT_PROFILE: dict[str, Any] = {
    "nama": "Pelajar SMK",
    "role": [],
    "skill": [],
    "hindari": [],
    "hanya_remote": False,
    "syarat_kata": 0,
}


def load_profile(path: str | Path | None = None) -> dict[str, Any]:
    """Muat profil dari file TOML; kalau tidak ada, pakai default."""
    if path is None:
        path = Path(__file__).resolve().parents[2] / "profile.toml"
    path = Path(path)
    profile = dict(DEFAULT_PROFILE)
    if path.exists():
        with path.open("rb") as fh:
            profile.update(tomllib.load(fh))
    return profile


def _hits(text: str, keywords: list[str]) -> list[str]:
    """Cari kata kunci dengan BATAS KATA, bukan substring.

    Dulu dipakai `k in text` (substring) dan itu menghasilkan kecocokan palsu
    yang meyakinkan: "las" cocok dengan "class", "intern" cocok dengan
    "internal", "cnc" cocok dengan "cncxxx". Untuk lowongan kerja, skor yang
    terlalu percaya diri sama bahayanya dengan skor yang terlalu rendah — jadi
    dicari per kata utuh.
    """
    low = text.lower()
    out = []
    for k in keywords:
        kl = k.lower().strip()
        if not kl:
            continue
        # kata utuh: boleh diapit spasi/tanda baca, tidak boleh huruf/angka
        if re.search(rf"(?<![a-z0-9]){re.escape(kl)}(?![a-z0-9])", low):
            out.append(k)
    return out


def fit_score(job: Job, profile: dict[str, Any]) -> tuple[int, list[str]]:
    """Kembalikan (skor 0-100, daftar alasan kenapa)."""
    text = job.text().lower()
    total = 0
    notes: list[str] = []

    role = profile.get("role") or []
    skill = profile.get("skill") or []
    avoid = profile.get("hindari") or []

    role_hits = _hits(text, role)
    skill_hits = _hits(text, skill)
    avoid_hits = _hits(text, avoid)

    if role_hits:
        total += min(45, 15 * len(role_hits))
        notes.append("role cocok: " + ", ".join(role_hits[:4]))
    if skill_hits:
        total += min(45, 9 * len(skill_hits))
        notes.append("skill cocok: " + ", ".join(skill_hits[:5]))
    if avoid_hits:
        total -= min(40, 20 * len(avoid_hits))
        notes.append("tidak cocok: " + ", ".join(sorted(set(avoid_hits))[:4]))

    # jarak/remote
    if profile.get("hanya_remote") and not job.is_remote:
        total -= 25
        notes.append("bukan remote (profil minta remote)")
    elif job.is_remote:
        total += 5
        notes.append("remote")

    # level: pemula
    txt = job.text().lower()
    if re.search(r"\b(intern|internship|magang|junior|entry[ -]?level|fresh graduate|apprentice)\b", txt):
        total += 12
        notes.append("level pemula/magang")
    if re.search(r"\bsenior\b|\bmanager\b|\blead\b", txt):
        total -= 15
        notes.append("butuh level senior")

    # industri teknik
    if any(k.lower() in txt for k in ("mechanical", "mekanik", "mesin", "manufacturing", "maintenance", "fabrikasi", "cad", "cnc", "produksi")):
        total += 10
        notes.append("dunia teknik/mesin")

    return max(0, min(100, total)), notes