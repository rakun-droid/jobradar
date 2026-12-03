"""Uji pendeteksi lowongan palsu: contoh-contoh yang HARUS ditolak & diterima."""

from jobradar.legitimacy import analyze
from jobradar.models import Job


def make(desc: str, **kw):
    base = dict(source="tes", title="Tes", company="PT Tes", url="https://pttes.co.id/careers")
    base.update(kw)
    return Job(description=desc, **base)


SCAM = [
    "Segera daftar! Kerja dari rumah, tanpa pengalaman, penghasilan jutaan per minggu."
    " Kirim biaya pendaftaran Rp 200.000 dan scan KTP + nomor rekening.",
    "Modal awal deposit 500rb, profit otomatis pakai robot trading crypto."
    " Hubungi WA 081234567890.",
    "Bonus sponsor, downline, jaringan pemasaran, iuran bulanan."
    " Tanpa wawancara, langsung diterima, kirim OTP verifikasi.",
]

LEGIT = [
    "Teknisi Perawatan Mesin (sidang di Jakarta)\n"
    "Kualifikasi: SMK Teknik Mesin, mampu baca gambar teknik, bersedia shift.\n"
    "Benefit: BPJS, uang makan, thr. Proses seleksi: tes tertulis, wawancara teknis, wawancara HR.\n"
    "Kisaran gaji 3-5 juta/bulan.",
    "Mechanical Engineering Intern (remote, 6 bulan)\n"
    "Requirements: basic CAD, Python, vibration sensing.\n"
    "Gaji: $500/bulan. Tahap seleksi: assignment + 2 interview.",
]


def test_scams_ditokol():
    for desc in SCAM:
        v = analyze(make(desc))
        assert v.score < 50, f"seharusnya ditolak: {desc[:50]}… (skor {v.score})"
        assert v.penalties(), "harus ada alasan"


def test_legit_accepted():
    for desc in LEGIT:
        v = analyze(make(desc, url="https://industri.co.id/careers/magang"))
        assert v.score >= 50, f"seharusnya aman/waspada: {desc[:50]}… (skor {v.score})"
        assert v.flags


def test_employer_never_charges():
    v = analyze(make("Kirim biaya admin sebelum mulai kerja."))
    assert any(f.rule == "uang-jaminan" for f in v.penalties())


def test_otp_request_is_fatal():
    v = analyze(make("Lamar kerja mudah, kirim OTP untuk verifikasi lamaran."))
    assert v.label in ("BERBAHAYA", "WASPADA")