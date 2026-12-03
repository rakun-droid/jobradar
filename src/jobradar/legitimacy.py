"""Pendeteksi lowongan palsu dan penipuan lamaran kerja.

Prinsipnya: satu-satunya aturan yang benar-benar aman adalah
"perusahaan yang sah MEMBAYAR Anda, Anda tidak pernah membayar perusahaan".
Semua aturan di bawah ini adalah turunan dari prinsip itu.

Skor 0-100 (makin tinggi makin aman):
  80-100  AMAN        -> boleh lamar
  50-79   WASPADA     -> cek manual dulu (alamat kantor, NPWP, website resmi)
  0-49    BERBAHAYA   -> jangan lamar, hampir pasti penipuan

Dengan: Python standard library saja, tanpa dependency.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable

from .models import Job

# =====================================================================
# ATURAN PENIPUAN  (nama, pola regex, potongan poin, penjelasan)
# =====================================================================

RULES: list[tuple[str, str, int, str]] = [
    # --- 1. Lawan meminta uang / biaya ---------------------------------
    (
        "minta-uang",
        r"(?i)\b(transfer|kirim|setor|penyetoran)\s*(biaya|biayanya|uang|dp|deposit|jaminan)",
        45,
        "Pelamar diminta mengirim uang (biaya/DP/deposit) sebelum diterima",
    ),
    (
        "uang-jaminan",
        r"(?i)\b(uang|biaya)\s*(jaminan|pendaftaran|registrasi|seleksi|administrasi|admin)\b",
        40,
        "Dikenakan biaya pendaftaran/pengurusan administrasi",
    ),
    (
        "deposit-topup",
        r"(?i)\b(deposit|top[ -]?up|saldo|isi\s*saldo|modal\s*awal)\b",
        35,
        "Menuntut deposit/saldo/modal awal — ciri penipuan investasi atau judi",
    ),
    (
        "iuran-jaringan",
        r"(?i)\b(iuran|kontribusi)\s*(bulanan|member|pemasaran|join)\b|\bdownline\b|\bupline\b|\bmlm\b|"
        r"jaringan\s*pemasaran|bonus\s*sponsor|bisnis\s*online",
        35,
        "Bahasa MLM / bisnis jaringan — bukan pekerjaan, tapi skema rekrutmen",
    ),
    (
        "transfer-ke-rekening",
        r"(?i)(kirim|transfer|setor|bayar)\s*(ke|di|sebesar|sejumlah)?.{0,50}"
        r"\b(no\.?|nomor|rekening|rek)\s*\d{6,}",
        40,
        "Meminta kirim uang ke nomor rekening — sangat umum pada penipuan",
    ),
    (
        "dp-pelatihan",
        r"(?i)\b(dp|uang\s*muka|pendahuluan)\b.{0,40}(pelatihan|training|kursus|pembayaran)",
        35,
        "DP/pembayaran awal untuk 'pelatihan' — modus penipuan berkedok kerja",
    ),
    # --- 2. Menjanjikan penghasilan tidak masuk akal --------------------
    (
        "gaji-tidak-realistis",
        r"(?i)\b(juta|miliaran?)\s*(per\s*)?(hari|minggu|bulan)?.{0,30}\b(rp|rupiah|rp\.)\b\s*\d+|\b\d{6,}\s*(rb|ribu|jt|juta)\s*(per\s*)?(hari|minggu)",
        30,
        "Angka penghasilan tidak realistis untuk tingkat pemula",
    ),
    (
        "hasil-besar-tanpa-skill",
        r"(?i)(?:tanpa\s*(pengalaman|skill|kemampuan|ijazah)).{0,80}"
        r"(?:cepat|putih|besar|tinggi|cepat kaya|menghasilk)"
        r"|(?:cepat|putih|besar|tinggi|cepat kaya|menghasilk).{0,80}"
        r"(?:tanpa\s*(pengalaman|skill|kemampuan|ijazah))",
        30,
        "Menjanjikan penghasilan besar tanpa persyaratan — janji kosong khas penipuan",
    ),
    (
        "penghasilan-pasif",
        r"(?i)(penghasilan|income|gaji)\s*(pasif|otomatis|tanpa\s*kerja)",
        28,
        "Menjanjikan penghasilan pasif — biasanya menyembunyikan skema deposit/investasi",
    ),
    (
        "kuota-panaan",
        r"(?i)(kuota|slot)\s*(terbatas|sisa|hanya).{0,40}(orang|peserta|member).{0,20}\b"
        r"|buruan|segera\s*daftar|hanya\s*untuk\s*hari\s*ini|penawaran\s*terbatas",
        15,
        "Tekanan waktu artifisial (kuota terbatas/cepat daftar)",
    ),
    # --- 3. Kontak lewat kanal pribadi / email gratis -------------------
    (
        "kontak-whatsapp",
        r"(?i)\b(wa|whatsapp|telegram|line|wechat)\b[^\n]{0,24}\b\d{7,}",
        25,
        "Proses rekrutmen dilempar ke chat pribadi, bukan email resmi perusahaan",
    ),
    (
        "email-gratis",
        r"(?i)\b[a-z0-9._%+-]+@(gmail|yahoo|outlook|hotmail)\.com\b",
        22,
        "Perusahaan memakai email gratis — perusahaan sah punya domain sendiri",
    ),
    (
        "tautan-pendek",
        r"(?i)\b(bit\.ly|tinyurl|shorturl|is\.gd|t\.co|goo\.gl|cutt\.ly)\b",
        20,
        "Link pendek menyembunyikan destinasi asli",
    ),
    (
        "link-tidak-resmi",
        r"(?i)https?://",  # dipakai bersama aturan domain (lihat bonus)
        0,
        "",
    ),
    # --- 4. Meminta data sensitif ---------------------------------------
    (
        "minta-ktp",
        r"(?i)(scan|kirim|foto|file).{0,40}\bktp\b|\bktp\b.{0,40}(scan|foto|nomer|nomor|data)",
        28,
        "Pemohonan KTP/identitas di tahap awal — sering dipasu identitas",
    ),
    (
        "data-bank",
        r"(?i)(nomor|no\.?)\s*rekening|rincian\s*(rekening|perbankan)|kartu\s*(atm|kredit|debit)",
        30,
        "Meminta informasi rekening/kartu — penipuan finansial",
    ),
    (
        "data-otp",
        r"(?i)\botp\b|\bpin\b|\bcvv\b|kode\s*verifikasi",
        32,
        "Meminta OTP/PIN/CVV — TIDAK PERNAH dibutuhkan untuk melamar kerja",
    ),
    (
        "foto-selfie-identitas",
        r"(?i)(selfie|foto).{0,40}\b(ktp|identitas|kartu)\b|foto\s*berdiri\s*bersama",
        20,
        "Permintaan foto identitas pribadi — modus verifikasi palsu",
    ),
    # --- 5. Tidak ada proses seleksi ------------------------------------
    (
        "tanpa-wawancara",
        r"(?i)langsung\s*(diterima|kerja|bekerja)|tanpa\s*wawancara|tanpa\s*tes|tanpa\s*interview\b",
        18,
        "Tidak ada proses seleksi — perusahaan serius selalu wawancara",
    ),
    (
        "kerja-rumah-mahal",
        r"(?i)(kerja\s*(dari\s*)?rumah|work\s*from\s*home|wfh).{0,90}"
        r"(penghasilan|income|gaji|dibayar)\s*(besar|tinggi|jutaan|million)",
        22,
        "Kombinasi 'kerja dari rumah' + gaji besar = klasik lowongan palsu",
    ),
    # --- 6. Usaha ilegal / berisiko -------------------------------------
    (
        "crypto-forex",
        r"(?i)\b(crypto|bitcoin|forex|robot\s*trading|trading\s*otomatis|investasi\s*cair|profit\s%)\b",
        25,
        "Menawarkannya tertutup sebagai 'pekerjaan' — biasanya broker ilegal",
    ),
    (
        "judi",
        r"(?i)\b(judi|togel|slot|casino|bandar|idn\s*poker|deposit\s*wd)\b",
        45,
        "Industri judi — ilegal di Indonesia dan eksploitasi karyawan",
    ),
    # --- 7. Format mencurigakan -----------------------------------------
    (
        "serangan-kapital-emoji",
        r"(([A-Z]{6,}\s+){4,})|((?:[\U0001F300-\U0001FAFF\u2600-\u27BF]\s*){6,})",
        10,
        "Huruf kapital/emoji berlebihan — tidak profesional",
    ),
    (
        "deskripsi-tipis",
        r"^\s*$",  # ditangani khusus di analyze(): hanya dipicu kalau deskripsi sangat pendek
        8,
        "Deskripsi pekerjaan terlalu pendek/tidak jelas",
    ),
]

# =====================================================================
# SINYAL POSITIF (pola, bonus, penjelasan)  — menaikkan skor
# =====================================================================

POSITIVE: list[tuple[str, str, int, str]] = [
    (
        "tautan-karir-resmi",
        r"(?i)(careers?|jobs?|lowongan|join-us|hiring)\.|"
        r"/(careers?|jobs?|lowongan)|greenhouse\.io|lever\.co|workable\.com|"
        r"smartrecruiters\.com|ashbyhq\.com|recruitee\.com",
        12,
        "Tautan mengarah ke halaman karir resmi perusahaan/ATS tepercaya",
    ),
    (
        "jd-lengkap",
        r"(?i)(responsibilit|kualifikasi|qualification|requirement|persyaratan|deskripsi\s*pekerjaan|benefit|tunjangan)",
        10,
        "Deskripsi pekerjaan lengkap dan terstruktur",
    ),
    (
        "gaji-transparan",
        r"(?i)(\d{2,3}\s*(jt|juta|k|rb|ribu)\b|\$\s?\d{2,3}k?)\s*(/|per|sebulan|/bulan|bulan)",
        8,
        "Memberi kisaran gaji — praktik yang sehat",
    ),
    (
        "tahap-seleksi",
        r"(?i)(wawancara|interview)\s*(teknis|hr|user| akhir|stage|fase)|"
        r"(tahap|proses)\s*(seleksi|rekrutmen)",
        8,
        "Menjelaskan tahapan rekrutmen secara jelas",
    ),
    (
        "sumber-terpercaya",
        r"(?i)(remotive|arbeitnow|linkedin|jobstreet|glints|kalibrr)",
        6,
        "Termuat di papan lowongan yang punya proses kurasi",
    ),
]

# Domain email gratis milik konsumen
_FREE_MAIL = ("gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "mail.ru", "proton.me")

# Kata yang justru menunjukkan ini bukan iklan lowongan normal
_INDUSTRY_RISKY = ("judi", "togel", "slot", "casino", "forex", "crypto", "mlm", "binomo", "iq option")


@dataclass
class Flag:
    """Satu temuan dari analisa."""

    rule: str
    detail: str
    weight: int

    @property
    def is_penalty(self) -> bool:
        return self.weight < 0

    def __str__(self) -> str:  # pragma: no cover - kosmetik
        sign = "-" if self.weight < 0 else "+"
        return f"[{sign}{abs(self.weight)}] {self.detail}"


@dataclass
class Verdict:
    """Hasil analisa satu lowongan."""

    score: int
    flags: list[Flag] = field(default_factory=list)
    job_title: str = ""

    @property
    def label(self) -> str:
        if self.score >= 80:
            return "AMAN"
        if self.score >= 50:
            return "WASPADA"
        return "BERBAHAYA"

    @property
    def emoji(self) -> str:
        return {"AMAN": "✅", "WASPADA": "⚠️", "BERBAHAYA": "🚫"}[self.label]

    @property
    def is_safe(self) -> bool:
        return self.score >= 80

    def penalties(self) -> list[Flag]:
        return [f for f in self.flags if f.weight < 0]

    def bonuses(self) -> list[Flag]:
        return [f for f in self.flags if f.weight > 0]


def _domain_of(url: str) -> str:
    m = re.match(r"(?i)https?://([^/\s]+)", url or "")
    return m.group(1).lower() if m else ""


def _industry_hit(text: str) -> list[str]:
    t = text.lower()
    return [w for w in _INDUSTRY_RISKY if re.search(rf"(?i)\b{re.escape(w)}\b", t)]


def analyze(job: Job) -> Verdict:
    """Nilai satu lowongan. Kembalikan Verdict dengan skor + daftar alasan."""
    text = job.text()
    flags: list[Flag] = []
    score = 100

    # ---------------------------------------------------------------- aturan
    for name, pattern, weight, detail in RULES:
        if name == "deskripsi-tipis":
            # Deskripsi terlalu pendek DAN bukan daftar singkat (mis. hanya judul)
            plain = re.sub(r"<[^>]+>", " ", job.description or "")
            plain = re.sub(r"\s+", " ", plain).strip()
            if len(plain) < 120:
                flags.append(Flag(name, detail, -weight))
                score -= weight
            continue
        if name == "link-tidak-resmi":
            continue
        if weight and re.search(pattern, text):
            flags.append(Flag(name, detail, -weight))
            score -= weight

    # Bonus khusus: email gratis disebut sebagai kontak → sudah tercakup aturannya,
    # tapi kalau ada domain perusahaan resmi di URL, hukum sebagai sinyal positif.
    for name, pattern, weight, detail in POSITIVE:
        if weight and (re.search(pattern, job.url) or re.search(pattern, text)):
            flags.append(Flag(name, detail, weight))
            score += weight

    # ------------------------------------------------------------- kurung
    score = max(0, min(100, score))

    # ------------------------------------------------- heuristik gabungan
    plain_desc = len(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", job.description or "")).strip())
    risky = _industry_hit(text)

    if risky:
        flags.append(
            Flag("industri-berisiko", f"Industri berisiko disebut: {', '.join(sorted(set(risky)))}", -25)
        )
        score -= 25

    # Minta uang + minta dokumen identitas = kombinasi paling umum penipuan
    kinds = {f.rule for f in flags if f.weight < 0}
    if "minta-uang" in kinds or "uang-jaminan" in kinds or "deposit-topup" in kinds:
        if "minta-ktp" in kinds or "data-bank" in kinds or "data-otp" in kinds:
            flags.append(
                Flag(
                    "kombinasi-mematikan",
                    "Lowongan meminta uang DAN data identitas/bank — ini penipuan, jangan lanjutkan",
                    -35,
                )
            )
            score -= 35

    # Lowongan terlalu bagus untuk kenyataan: gaji besar + tanpa pengalaman + remote
    if {"gaji-tidak-realistis", "hasil-besar-tanpa-skill"} <= kinds and job.is_remote:
        flags.append(
            Flag(
                "terlalu-bagus",
                "Remote + gaji besar + tanpa pengalaman: kombinasi mustahil",
                -20,
            )
        )
        score -= 20

    score = max(0, min(100, score))
    return Verdict(score=score, flags=sorted(flags, key=lambda f: f.weight), job_title=job.title)


def analyze_many(jobs: Iterable[Job]) -> list[tuple[Job, Verdict]]:
    """Nilai banyak lowongan sekaligus."""
    return [(j, analyze(j)) for j in jobs]