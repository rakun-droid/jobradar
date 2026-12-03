"""Struktur data lowongan kerja.

Satu kelas Job dipakai untuk semua sumber (Remotive, Arbeitnow, dst) supaya
modul penilaian tidak perlu tahu dari mana datanya datang.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


def _as_text(value: Any) -> str:
    """Ubah nilai apa pun jadi string, aman untuk None."""
    return "" if value is None else str(value)


@dataclass
class Job:
    source: str                 # nama sumber, mis. "remotive"
    title: str                  # judul posisi
    company: str                # nama perusahaan
    url: str                    # tautan lamar
    location: str = ""          # "Remote - Worldwide", "Jakarta", ...
    remote: bool = False
    tags: list[str] = field(default_factory=list)
    salary: str = ""
    description: str = ""       # deskripsi (HTML atau teks)
    published_at: Optional[datetime] = None
    category: str = ""

    # ------------------------------------------------------------------
    def text(self) -> str:
        """Gabungan semua teks yang bisa mengandung tanda penipuan."""
        return "\n".join(
            [
                self.title,
                self.company,
                self.location,
                self.salary,
                " ".join(self.tags),
                self.description,
            ]
        )

    @property
    def is_remote(self) -> bool:
        return self.remote or "remote" in f"{self.location} {self.job_type}".lower()

    @property
    def job_type(self) -> str:
        return getattr(self, "_job_type", "")

    @job_type.setter
    def job_type(self, value: str) -> None:
        self._job_type = _as_text(value)

    def days_old(self) -> Optional[int]:
        """Umur lowongan dalam hari, atau None kalau tidak diketahui.

        Tanggal dari API datang dalam berbagai bentuk (ada yang aware UTC,
        ada yang naive), jadi keduanya dinormalkan dulu.
        """
        if not self.published_at:
            return None
        then = self.published_at
        if then.tzinfo is None:
            then = then.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        return max(0, (now - then).days)

    def short(self, width: int = 34) -> str:
        """Ringkasan satu baris untuk tabel."""
        t = self.title or "(tanpa judul)"
        if len(t) > width:
            t = t[: width - 1] + "…"
        return t