"""CLI: `python -m jobradar search <kata kunci>`."""

from __future__ import annotations

import argparse
import sys
from typing import Iterable

from . import __version__, legitimacy, scoring
from .scoring import load_profile
from .report import console_report, markdown_report
from .sources import SOURCES, get_source


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="jobradar",
        description="Cari lowongan kerja yang ASLI — otomatis menolak yang palsu/penipuan.",
    )
    p.add_argument("--version", action="version", version=f"jobradar {__version__}")
    p.add_argument("--profile", help="path ke profile.toml", default=None)

    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="cari lowongan sesuai kata kunci")
    s.add_argument("query", nargs="?", default="", help="mis. mechanical, maintenance, python")
    s.add_argument("-l", "--limit", type=int, default=20, help="jumlah lowongan (default 20)")
    s.add_argument("-s", "--source", action="append", choices=sorted(SOURCES),
                   help="batasi sumber (bisa diulang)")
    s.add_argument("--min-aman", type=int, default=50, help="skor keamanan minimal (default 50)")
    s.add_argument("--min-cocok", type=int, default=0, help="skor kecocokan minimal (default 0)")
    s.add_argument("--only-aman", action="store_true", help="sembunyikan yang berisiko")
    s.add_argument("--md", metavar="FILE", help="simpan laporan Markdown ke FILE")
    s.add_argument("--show-rejected", action="store_true", help="tampilkan yang ditolak")

    c = sub.add_parser("check", help="periksa satu lowongan dari teks (uji aturan)")
    c.add_argument("teks", nargs="+", help="teks deskripsi lowongan yang mau diperiksa")
    c.add_argument("--gap", action="store_true",
                   help="tampilkan kemampuan yang kurang dari profilmu")

    k = sub.add_parser("kosakata", help="daftar kemampuan yang dikenali alat")
    k.add_argument("--cari", help="saring kata ini")

    s.add_argument("--gap", action="store_true",
                   help="tampilkan kemampuan yang kurang dari profilmu (per lowongan)")
    s.add_argument("--limit-gap", type=int, default=6,
                   help="berapa kemampuan kurang yang ditampilkan (default 6)")

    d = sub.add_parser("sources", help="daftar sumber data")
    d.add_argument("--ping", action="store_true", help="cek tiap sumber hidup/mati")

    return p


def _collect(query: str, limit: int, names: Iterable[str]) -> list:
    jobs = []
    wanted = list(names) or list(SOURCES)
    for name in wanted:
        src = get_source(name)
        try:
            got = list(src.search(query=query, limit=limit))
        except Exception as exc:  # noqa: BLE001 - sumber mati tidak boleh mematikan CLI
            print(f"! sumber {name} error: {exc}", file=sys.stderr)
            continue
        print(f"· {name}: {len(got)} lowongan", file=sys.stderr)
        jobs.extend(got)
    return jobs[:limit] if limit else jobs


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    profile = scoring.load_profile(args.profile)

    if args.cmd == "sources":
        print("Sumber lowongan yang tersedia:")
        for n in sorted(SOURCES):
            src = get_source(n)
            if args.ping:
                try:
                    n_found = len(list(src.search(query="", limit=1)))
                    print(f"  ✓ {n:<12} hidup ({n_found} contoh)")
                except Exception as exc:  # noqa: BLE001
                    print(f"  ✗ {n:<12} mati: {exc}")
            else:
                print(f"  · {n}")
        return 0

    if args.cmd == "kosakata":
        from .kosakata import SKILL_TOKENS, kosakata_teks

        kata = kosakata_teks()
        if args.cari:
            q = args.cari.lower()
            kata = [k for k in kata if q in k.lower()]
        print(f"Kemampuan yang dikenali alat ({len(kata)} token):")
        print("(dari career-ops-hq/career-ops, MIT + tambahan teknik mesin)\n")
        kolom = 4
        for i in range(0, len(kata), kolom):
            print("   " + "  ".join(f"{k[:20]:<22}" for k in kata[i:i + kolom]))
        print(f"\nTotal token: {len(SKILL_TOKENS)}")
        return 0

    if args.cmd == "check":
        from .kesenjangan import catatan_honest
        from .models import Job

        job = Job(source="manual", title="Lowongan diperiksa", company="?", url="", description=" ".join(args.teks))
        v = legitimacy.analyze(job)
        fit, notes = scoring.fit_score(job, profile)
        gap_map = {}
        if args.gap:
            from .kesenjangan import bandingkan

            gap_map[(job.title, job.source)] = bandingkan(job.text(), profile)
        print(console_report([(job, v, fit, notes)], title="PEMERIKSAAN LOWONGAN",
                             gap=gap_map or None))
        if gap_map:
            g = next(iter(gap_map.values()))
            print()
            for c in catatan_honest(g):
                print(f"• {c}")
        return 0 if v.is_safe else 2

    # ---- search ----
    jobs = _collect(args.query, args.limit, args.source or [])
    rows = []
    for job in jobs:
        v = legitimacy.analyze(job)
        fit, notes = scoring.fit_score(job, profile)
        rows.append((job, v, fit, notes))

    if args.only_aman:
        rows = [r for r in rows if r[1].score >= args.min_aman]
    else:
        rows = [r for r in rows if r[1].score >= args.min_aman or args.show_rejected]

    # urutkan: aman dulu, lalu yang paling cocok
    rows.sort(key=lambda r: (r[1].score >= args.min_aman, r[2], r[1].score), reverse=True)

    gap_map = {}
    if getattr(args, "gap", False):
        from .kesenjangan import bandingkan

        profile = load_profile(getattr(args, "profile", None))
        for job, verdict, fit, notes in rows:
            gap_map[(job.title, job.source)] = bandingkan(job.text(), profile)

    print(console_report(rows, title=f"HASIL: {args.query or 'semua lowongan'}",
                         gap=gap_map or None, max_gap=getattr(args, "limit_gap", 6)))

    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(markdown_report(rows))
        print(f"\nLaporan Markdown disimpan ke: {args.md}")

    aman = sum(1 for r in rows if r[1].score >= args.min_aman)
    return 0 if aman else 1


def run() -> None:  # pragma: no cover
    raise SystemExit(main())


if __name__ == "__main__":  # pragma: no cover
    run()