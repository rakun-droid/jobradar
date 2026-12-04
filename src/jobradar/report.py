"""Pelapor: tampilkan hasil di terminal dan simpan jadi Markdown."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Iterable

from .legitimacy import Verdict
from .models import Job
from .scoring import fit_score

BAR_SAFE = "✅"
BAR_WARN = "⚠️"
BAR_BAD = "🚫"


def _ec(label: str) -> str:
    return {"AMAN": BAR_SAFE, "WASPADA": BAR_WARN, "BERBAHAYA": BAR_BAD}[label]


def console_report(
    rows: list[tuple[Job, Verdict, int, list[str]]],
    title: str = "HASIL PENCARIAN",
    gap: dict | None = None,
    max_gap: int = 6,
) -> str:
    """Bangun tabel teks untuk terminal."""
    lines: list[str] = []
    lines.append("=" * 78)
    lines.append(f" {title}")
    lines.append(f" {len(rows)} lowongan dinilai — {datetime.now():%Y-%m-%d %H:%M}")
    lines.append("=" * 78)

    approved = [r for r in rows if r[1].score >= 50]
    risky = [r for r in rows if r[1].score < 50]
    lines.append(f" Layak diperhatikan: {len(approved)}   |   Berisiko tinggi (ditolak): {len(risky)}")
    lines.append("")

    if not rows:
        lines.append(" (tidak ada hasil — coba kata kunci lain)")
        return "\n".join(lines)

    for job, verdict, fit, notes in rows:
        lines.append(f"{verdict.emoji} {job.title[:60]}")
        lines.append(f"    perusahaan : {job.company or '?'}")
        lines.append(f"    lokasi     : {job.location or '?'} {'· remote' if job.is_remote else ''}")
        lines.append(f"    asal       : {job.source} | umur: "
                     f"{(str(job.days_old()) + ' hari') if job.days_old() is not None else '?'}")
        lines.append(f"    KEAHILAN  : {verdict.label:<9} ({verdict.score}/100)   "
                     f"COCOK: {fit}/100")
        if gap:
            kunci = (job.title, job.source)
            g = gap.get(kunci)
            if g is not None:
                lines.append(f"    COCOK SKILL : {g.persen_cocok}% ({g.tingkat_kekurangan})")
                if g.punya:
                    lines.append(f"       sudah punya : {', '.join(g.punya[:max_gap])}")
                if g.didukung:
                    lines.append(f"       didukung    : {', '.join(g.didukung[:max_gap])}")
                if g.kurang_wajib:
                    lines.append(f"       KURANG      : {', '.join(g.kurang_wajib[:max_gap])}")
                if g.kurang_tambah:
                    lines.append(f"       kurang (tmbh): {', '.join(g.kurang_tambah[:max_gap])}")
        if verdict.penalties():
            lines.append("    🚩 alasan ditolak / bahaya:")
            for f in verdict.penalties():
                lines.append(f"       - {f.detail} (skor -{abs(f.weight)})")
        if verdict.bonuses():
            lines.append("    👍 tanda kredibel:")
            for f in verdict.bonuses():
                lines.append(f"       + {f.detail} (+{f.weight})")
        if notes:
            lines.append(f"    📎 catatan: {', '.join(notes[:3])}")
        lines.append(f"    🔗 {job.url}")
        lines.append("-" * 78)

    lines.append("")
    lines.append("Aturan utama: perusahaan SAH tidak pernah meminta Anda membayar.")
    return "\n".join(lines)


def markdown_report(rows: list[tuple[Job, Verdict, int, list[str]]]) -> str:
    """Bangun laporan Markdown yang bisa dikirim ke orang tua/guru."""
    out: list[str] = []
    out.append("# Laporan Pencarian Kerja — JobRadar")
    out.append("")
    out.append(f"Dibuat: {datetime.now():%Y-%m-%d %H:%M} · Lowongan dinilai: {len(rows)}")
    out.append("")
    out.append("> **Aturan #1:** perusahaan yang sah tidak pernah meminta Anda membayar.")
    out.append("")

    safe = [r for r in rows if r[1].score >= 50]
    out.append(f"## ✅ Layak dilamar ({len(safe)})")
    out.append("")
    if safe:
        out.append("| Judul | Perusahaan | Lokasi | Asal | Aman | Cocok | Tautan |")
        out.append("|---|---|---|---|---|---|---|")
        for job, v, fit, _ in safe:
            out.append(
                f"| {job.title[:44]} | {job.company[:24]} | {(job.location or '')[:20]} "
                f"| {job.source} | {v.score} | {fit} | [lamar]({job.url}) |"
            )
    else:
        out.append("_belum ada yang layak_")
    out.append("")

    risky = [r for r in rows if r[1].score < 50]
    out.append(f"## 🚫 Ditolak otomatis ({len(risky)})")
    out.append("")
    if risky:
        out.append("| Judul | Perusahaan | Asal | Aman | Alasan |")
        out.append("|---|---|---|---|---|")
        for job, v, fit, _ in risky:
            reason = "; ".join(f.detail for f in v.penalties()[:2]) or "tanda bahaya"
            out.append(f"| {job.title[:38]} | {job.company[:22]} | {job.source} | {v.score} | {reason[:80]} |")
    else:
        out.append("_tidak ada_")
    out.append("")
    return "\n".join(out)