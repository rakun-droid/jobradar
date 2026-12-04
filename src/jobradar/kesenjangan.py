"""Bandingkan lowongan dengan kemampuan kamu — "apa yang kurang".

DIPENGARAHI OLEH: career-ops-hq/career-ops (MIT), `jd-skill-gap.mjs`.
Di sana modul ini disebut "Zero-LLM JD skill-gap checker": ia membaca deskripsi
lowongan, mengeluarkan daftar kemampuan yang diminta, lalu membandingkannya
dengan CV dalam **tiga ember**:

    punya      — kemampuan itu memang ditulis di CV
    didukung   — bukan di daftar keterampilan, tapi muncul di tulisan lain CV
                 (mis. disebut dalam pengalaman kerja)
    kurang     — lowongan memintanya, di CV tidak ada jejak sama sekali

Aturan penting yang dipegang dari sumbernya: **alat ini cuma melaporkan,
tidak pernah menambahkan kemampuan.** Tidak ada yang mengaku "kamu sudah bisa
mengelas" hanya karena kata itu muncul di sebelah kata lain. Ini sengaja, agar
kamu tidak salah menilai diri.

Versi ini menyesuaikan untuk JobRadar: bukan CV, tapi profil kamu
(`profile.toml`), yang bentuknya daftar kemampuan.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .kosakata import extract_skills, extract_skills_by_class


@dataclass
class Kekurangan:
    """Hasil banding satu lowongan dengan profil kamu."""

    punya: list[str] = field(default_factory=list)
    didukung: list[str] = field(default_factory=list)
    kurang_wajib: list[str] = field(default_factory=list)
    kurang_tambah: list[str] = field(default_factory=list)
    # kemampuan yang lowongan sebut sebagai "nilai tambah" dan kamu sudah punya
    bonus: list[str] = field(default_factory=list)
    jumlah_diminta: int = 0

    @property
    def persen_cocok(self) -> int:
        """Seberapa besar kewajiban yang sudah kamu penuhi (0–100).

        Sengaja dihitung dari yang WAJIB saja. Kemampuan "nilai tambah" yang
        kamu punya dilaporkan terpisah (`bonus`) supaya angkanya tidak
        melebihi 100% dan terdengar lebih hebat daripada kenyataan.
        """
        if not self.jumlah_diminta:
            return 100
        terpenuhi = len(self.punya) + len(self.didukung)
        return min(100, round(100 * terpenuhi / self.jumlah_diminta))

    @property
    def tingkat_kekurangan(self) -> str:
        """Kesan kasar untuk dibaca cepat."""
        p = self.persen_cocok
        if p >= 75:
            return "sebanding"
        if p >= 40:
            return "bisa didengar"
        return "perlu banyak belajar"

    def ringkas(self) -> str:
        baris = [
            f"cocok {self.persen_cocok}% ({self.tingkat_kekurangan})",
            f"sudah punya : {', '.join(self.punya) or '—'}",
        ]
        if self.didukung:
            baris.append(f"didukung    : {', '.join(self.didukung)}")
        if self.kurang_wajib:
            baris.append(f"kurang      : {', '.join(self.kurang_wajib)}")
        if self.kurang_tambah:
            baris.append(f"kurang (tmbh): {', '.join(self.kurang_tambah)}")
        return "\n".join(baris)


def _profil_teks(profile: dict) -> tuple[str, set[str]]:
    """Gabungkan seluruh isi profil jadi satu teks + set kemampuan eksplisit."""
    bagian_teks: list[str] = []
    eksplisit: set[str] = set()

    for kunci in ("skill", "skills", "kemampuan"):
        nilai = profile.get(kunci) or []
        if isinstance(nilai, str):
            nilai = [n for n in (n.strip() for n in nilai.split(",")) if n]
        for s in nilai:
            eksplisit.add(s)
            bagian_teks.append(str(s))

    for kunci in ("role", "posisi", "bidang", "catatan", "tentang"):
        nilai = profile.get(kunci) or []
        if isinstance(nilai, str):
            nilai = [n]
        bagian_teks.extend(str(x) for x in nilai)

    # pendidikan & proyek juga bukti kemampuan (dihitung sebagai "didukung",
    # bukan "punya" — supaya kamu tidak mengaku punya sesuatu yang cuma
    # pernah kamu sentuh di sekolah)
    for kunci in ("nama", "pengalaman", "proyek", "sertifikat"):
        nilai = profile.get(kunci)
        if isinstance(nilai, dict):
            bagian_teks.extend(str(v) for v in nilai.values() if isinstance(v, str))
        elif isinstance(nilai, str):
            bagian_teks.append(nilai)

    return " ; ".join(bagian_teks), eksplisit


def bandingkan(job_text: str, profile: dict) -> Kekurangan:
    """Bandingkan deskripsi lowongan dengan profil. Tidak ada yang dianggap
    'punya' kalau memang tidak tertulis."""
    teks_profil, eksplisit = _profil_teks(profile)
    punya_eksplisit = {k for k in (extract_skills(x) for x in eksplisit) for k in k}
    didukung = extract_skills(teks_profil) - punya_eksplisit

    diminta = extract_skills_by_class(job_text)
    wajib, tambah = diminta["wajib"], diminta["tambah"]

    # yang benar-benar punya (tertulis di daftar kemampuan)
    punya = sorted(wajib & punya_eksplisit)
    # yang muncul di bagian lain profil (pendidikan/pengalam) — didukung
    didukung_wajib = sorted(wajib & didukung)
    bonus = sorted(tambah & (punya_eksplisit | didukung))

    kurang_wajib = sorted(wajib - punya_eksplisit - didukung)
    kurang_tambah = sorted(tambah - punya_eksplisit - didukung)

    return Kekurangan(
        punya=punya,
        didukung=didukung_wajib,
        kurang_wajib=kurang_wajib,
        kurang_tambah=kurang_tambah,
        bonus=bonus,
        jumlah_diminta=len(wajib),
    )


def belajar_apa(kurang: Kekurangan, batas: int = 6) -> list[str]:
    """Daftar kemampuan yang sebaiknya dipelajari dulu, paling sering dulu."""
    semua = kurang.kurang_wajib + kurang.kurang_tambah
    return semua[:batas]


def catatan_honest(kurang: Kekurangan) -> list[str]:
    """Kalimat jujur, bukan motivasi palsu."""
    out: list[str] = []
    if kurang.kurang_wajib:
        out.append(
            f"lowongan ini minta {len(kurang.kurang_wajib)} kemampuan yang belum "
            "tertulis di profilmu: " + ", ".join(kurang.kurang_wajib[:5])
        )
    else:
        out.append("semua kemampuan wajib di lowongan ini sudah kamu punya.")
    if kurang.punya:
        out.append("keunggulanmu: " + ", ".join(kurang.punya[:5]))
    if kurang.tingkat_kekurangan == "perlu banyak belajar":
        out.append("kalau kekurangannya banyak, lamar tetap boleh — tapi siap "
                   "dijawab saat wawancara 'apa yang sedang kamu pelajari?'.")
    return out