"""Kosakata kemampuan (skill) — inti "apa yang diminta vs apa yang kamu punya".

DIPENGARAHI OLEH: career-ops-hq/career-ops (MIT), khususnya `skill-extract.mjs`
dan `jd-skill-gap.mjs`. Dua modul itu sengaja dirancang **zero-LLM** (aturan
saja, tanpa API key) karena itu juga yang cocok untuk komputer sekolah.

Yang dipelajari dari sana dan dijaga di sini:

1. **JANGAN ada alias "payung"** (kata mereka: "cloud" must never count as
   knowing AWS/GCP/Azure). Menyamakan "mesin" dengan "CNC", atau "mekanik"
   dengan "teknisi", akan membuat alat bilang kamu sudah punya sesuatu yang
   sebenarnya belum kamu punya — itu lebih berbahaya daripada diam.

2. **Ejaan berbeda harus dikenali.** Kosakata punya entri terpisah untuk
   "HuggingFace" dan "Hugging Face" yang menunjuk ke satu nama tampil yang
   sama. Alasannya: kalau satu ejaan hilang, alat berkata "kamu kurang
   kemampuan X" padahal itu sudah tertulis di CV — pesan salah yang terdengar
   meyakinkan.

3. **Istilah yang tabrakan dengan kata sehari-hari dibuang.** Mereka membuang
   'CSM' karena di iklan kerja itu lebih sering berarti "Customer Success
   Manager", bukan "Certified ScrumMaster". Padanan Indonesianya di bawah:
   'CNC' dibuang dari pencarian bebas, 'MS' dan 'SAP' hati-hati, 'las'
   dipertahankan tapi hanya sebagai kata utuh.

4. **Yang tidak ada di kosakata tidak dianggap kemampuan.** Ekstraktor hanya
   mengenali yang terdaftar. Ini disengaja: alat jujur membatasi dirinya, dan
   kamu bisa menambah sendiri.

Kosakata asli dari career-ops sebagian besar bahasa Inggris dan bidang
perangkat lunak. Di sini ditambah blok **teknik mesin / bengkel / Indonesia**
supaya cocok untuk lowongan magang SMK.
"""

from __future__ import annotations

import re
from typing import Iterable

# ---------------------------------------------------------------------------
# Kosakata. Pola regex (string), dicocokkan dari yang terpanjang lebih dulu.
# Bagian 1: diporting dari career-ops (MIT) — bidang perangkat lunak.
# Bagian 2: tambahan untuk teknik mesin / bengkel / Indonesia (buatan sendiri).
# ---------------------------------------------------------------------------

SKILL_TOKENS_SOFTWARE = [
    # bahasa pemrograman
    "JavaScript", "TypeScript", "Python", "Ruby", "Java", "Golang", "Rust",
    "PHP", "Kotlin", "Swift", "Scala", "Elixir", r"C\+\+", r"C#", r"\.NET", "SQL",
    # web
    "React Native", "React", "Angular", r"Vue\.?js", "Svelte", r"Next\.?js",
    "Django", "Flask", "FastAPI", "Rails", "Laravel", "Symfony", "Spring",
    r"Node\.?js", "NodeJS",
    # basis data
    "MongoDB", "MySQL", "PostgreSQL", "Postgres", "Redis", "Elasticsearch",
    # cloud / infra
    "AWS", "GCP", "Azure", "Docker", "Kubernetes", "k8s", "Terraform",
    "Ansible", "Helm", "Jenkins", r"GitHub Actions", r"GitLab CI", r"CI/CD",
    "Prometheus", "Grafana",
    # data / AI
    "PyTorch", "TensorFlow", "scikit-learn", "Pandas", "NumPy", "Spark",
    "MLflow", "LangChain", r"Hugging ?Face", "HuggingFace",
    "Retrieval[- ]Augmented Generation", "Large Language Models?",
    "Natural Language Processing", "Computer Vision", r"Prompt Engineering",
    # pengujian
    "pytest", "Selenium", "Playwright", "Cypress", "Postman", "TDD", "BDD",
    # sertifikasi & metode (yang tidak tabrakan dengan kata biasa)
    "PMP", "PMBOK", "CAPM", "PRINCE2", "PRINCE 2", "ITIL", "Six[- ]Sigma",
    "Lean Six[- ]Sigma",
]

# Blok teknik mesin — dipakai untuk lowongan magang/entry-level SMK.
# Urutan: variasi panjang dulu supaya "AutoCAD Mechanical" dikenali utuh.
SKILL_TOKENS_MESIN = [
    # perancangan / CAD
    "AutoCAD", "AutoCAD Mechanical", r"Solid\s?Works", r"SolidWorks", "Inventor",
    "Fusion 360", "CATIA", "Creo", "FreeCAD", "Siemens NX", r"NX\s?CAD",
    "SketchUp", "Revit", "DraftSight",
    # manufaktur / pengelasan
    "CNC", r"CNC (?:turning|milling|lathe|machine)", "Bubut", "Milling",
    r"Machining", "Fraise", "Press brake", r"\bSMAW\b", r"\bGMAW\b",
    r"\bGTAW\b", "Mig", r"\bTIG\b", "Las", "Pengelasan", "Welding",
    "Soldering", "Brazing", "Sheet metal", "Sheet-metal",
    # perawatan & listrik
    "Preventive maintenance", "Predictive maintenance", "Perawatan mesin",
    "Perawatan",   # bentuk pendek, dipakai banyak di iklan lokal
    "Pemeliharaan mesin", r"\bPLC\b", r"\bHMI\b", "Inverter", r"\bVFD\b",
    "Motor listrik", "Sistem hidrolik", "Hidrolik", "Pneumatik",
    "Pneumatic", "Bearing", "Bantalan", "Gearbox", "Kopling",
    "Statis mesin", "Align bor", "Dial indicator", "Micrometer", "Jangka sorong",
    "Caliper", "Thread gauge", r"\bMSME\b",
    # instrumentasi / IoT (yang bisa dipakai anak teknik mesin)
    "Arduino", "ESP32", "Raspberry Pi", r"\bMPU6050\b", r"\bMPU-?9250\b",
    r"\bADC\b", "Sensor getaran", "Sensor suhu", "Sensor arus",
    r"\bI2C\b", r"\bSPI\b", r"\bMQTT\b", "Modbus", "Proteus",
    # metode & mutu
    "5S", "Kaizen", r"\bTPM\b", r"\bISO\s?10816\b", r"\bISO\s?9001\b",
    r"\bOEE\b", r"\bFMEA\b", "Root cause", "Akar masalah",
    # perkakas & bahan
    "Teknik mesin", "Mekatronika", "Manufaktur", "Produksi", r"\bQ[CQR]P?\b",
    "Engineering drawing", "Gambar teknik", r"\bGD&?T\b", "Toleransi",
    "Metrologi", "Penanganan material",
    # konteks bengkel / produksi (kata kerja, bukan jabatan)
    "Bengkel", "Maintenance", "Perakitan", "Assembly", "Fabrikasi",
    "Kalibrasi", "Operator mesin", "CNC machining", r"\bFabrication\b",
    "Pengoperasian mesin", "Pembacaan gambar", "Blueprint",
    # administrasi bengkel
    "K3", "Keselamatan kerja", r"\bK3LH\b", "Teknik perbaikan", "Overhaul",
]

SKILL_TOKENS = SKILL_TOKENS_SOFTWARE + SKILL_TOKENS_MESIN

# ---------------------------------------------------------------------------
# Nama tampil: beberapa ejaan → satu nama. Tujuannya agar CV dengan ejaan
# "HuggingFace" dan iklan dengan "Hugging Face" tidak dianggap dua hal berbeda.
# ---------------------------------------------------------------------------
CANONICAL: dict[str, str] = {
    "huggingface": "Hugging Face",
    "hugging face": "Hugging Face",
    "k8s": "Kubernetes",
    "nodejs": "Node.js",
    "node js": "Node.js",
    "postgres": "PostgreSQL",
    "c++": "C++",
    "ci/cd": "CI/CD",
    "sklearn": "scikit-learn",
    "scikit-learn": "scikit-learn",
    # teknik mesin (ejaan Indonesia / Inggris dipakai bergantian)
    "las": "Pengelasan",
    "welding": "Pengelasan",
    "pengelasan": "Pengelasan",
    "soldering": "Soldering",
    "bubut": "Bubut (turning)",
    "lathe": "Bubut (turning)",
    "turning": "Bubut (turning)",
    "milling": "Milling",
    "fraise": "Milling",
    "fraise-milling": "Milling",
    "hidrolik": "Hidrolik",
    "pneumatic": "Pneumatik",
    "pneumatik": "Pneumatik",
    "bearing": "Bearing/bantalan",
    "bantalan": "Bearing/bantalan",
    "perawatan mesin": "Perawatan mesin",
    "pemeliharaan mesin": "Perawatan mesin",
    "preventive maintenance": "Perawatan preventif",
    "predictive maintenance": "Perawatan prediktif",
    "gambar teknik": "Gambar teknik",
    "engineering drawing": "Gambar teknik",
    "perawatan": "Perawatan mesin",
    "maintenance": "Perawatan mesin",
    "membaca gambar": "Pembacaan gambar",
    "baca gambar": "Pembacaan gambar",
    "pembacaan gambar": "Pembacaan gambar",
    "cnc turning": "CNC turning",
    "cnc milling": "CNC milling",
    "bubut": "Bubut (turning)",
    "lathe": "Bubut (turning)",
    "turning": "Bubut (turning)",
    "plc": "PLC",
    "cnc": "CNC",
    "iot": "IoT",
    "k3": "K3 (keselamatan kerja)",
    "keselamatan kerja": "K3 (keselamatan kerja)",
    "cnc": "CNC",
    "autocad": "AutoCAD",
    "assembly": "Perakitan",
    "perakitan": "Perakitan",
    "fabrication": "Fabrikasi",
    "fabrikasi": "Fabrikasi",
    "calibration": "Kalibrasi",
    "kalibrasi": "Kalibrasi",
    "workshop": "Bengkel",
    "bengkel": "Bengkel",
    "maintenance": "Perawatan mesin",
    "blueprint": "Pembacaan gambar",
    "pembacaan gambar": "Pembacaan gambar",
    "engineering drawing": "Gambar teknik",
    "machining": "Machining",
    "plc": "PLC",
    "cnc machining": "CNC machining",
    "cnc turning": "CNC turning",
    "smaw": "SMAW (las busur)",
    "gmaw": "GMAW (las MIG)",
    "gtaw": "GTAW (las TIG)",
    "tig": "GTAW (las TIG)",
    "mig": "GMAW (las MIG)",
    "esp32": "ESP32",
    "arduino": "Arduino",
    "mpu6050": "MPU6050",
    "autocad mechanical": "AutoCAD Mechanical",
    "solidworks": "SolidWorks",
    "solid works": "SolidWorks",
}

# ---------------------------------------------------------------------------
# Token yang sengaja TIDAK dicari bebas (hanya berdiri sendiri / dibuang),
# karena kepanjangannya tabrakan dengan kata sehari-hari. Padanan aturan
# career-ops yang membuang 'CSM'.
# ---------------------------------------------------------------------------
CASE_SENSITIVE_ONLY = {
    # "safe" kata Inggris biasa, "Go" nama bahasa, "Las" bisa salah paham
    "Go", "GoLang", "SAFe", "MS", "SAP", "R", "C", "N", "TIG", "Mig",
}

# Kata yang terlalu umum supaya dianggap kemampuan.
BANNED_AS_SKILL = {
    "experience", "pengalaman", "kerja", "tahun", "skill", "kemampuan",
    "mesin",        # payung: "mesin" tidak otomatis berarti CNC/bubut/bearing
    "teknik",       # payung
    "mekanik",      # payung: "mekanik" tidak sama dengan "teknisi mesin"
    "software", "tool", "alat", "data", "team", "teamwork", "komunikasi",
}


def _tampilan(token_pattern: str) -> str | None:
    """Nama tampil dari pola token, kalau polanya tidak memakai karakter regex."""
    if any(ch in token_pattern for ch in "\\+*?()[]|{}^$"):
        return None
    return token_pattern.strip()


# peta huruf-kecil -> nama tampil rapi ("bengkel" -> "Bengkel")
DISPLAY: dict[str, str] = {}
for _t in SKILL_TOKENS:
    _d = _tampilan(_t)
    if _d:
        DISPLAY.setdefault(_t.lower(), _d)


def _pola_utama() -> re.Pattern[str]:
    """Satu regex alternation, token terpanjang lebih dulu."""
    parts = sorted(SKILL_TOKENS, key=len, reverse=True)
    return re.compile(r"(?<![A-Za-z0-9])(" + "|".join(parts) + r")(?![A-Za-z0-9])", re.IGNORECASE)


_PATTERN = _pola_utama()


def canonicalize(token: str) -> str:
    """Satukan ejaan ke satu nama tampil. Yang tak dikenal diteruskan apa adanya.

    Urutan: alias eksplisit (menggabung Indonesia/Inggris) → nama tampil rapi
    → biarkan seperti aslinya.
    """
    t = " ".join(token.strip().split()).lower().strip(".,;:()")
    if t in CANONICAL:
        return CANONICAL[t]
    if t in DISPLAY:
        return DISPLAY[t]
    return token.strip()


def extract_skills(text: str) -> set[str]:
    """Semua kemampuan yang dikenali di dalam teks (JD/CV/profil)."""
    if not text:
        return set()
    hasil: set[str] = set()
    for m in _PATTERN.finditer(text):
        mentah = m.group(1)
        if mentah.lower().strip() in BANNED_AS_SKILL:
            continue
        hasil.add(canonicalize(mentah))
    return hasil


MARKER_TAMBAH = (
    "nice to have", "preferred", "a plus", "bonus", "nilai tambah",
    "lebih diutamakan", "diutamakan", "opsional", "optional", "desirable",
    "lebih baik", "bila memungkinkan",
)


def _segmen(baris: str) -> list[tuple[str, str]]:
    """Potong satu baris di penanda 'nilai tambah' supaya tidak seluruh baris
    ikut dianggap opsional (kasus umum: "Syarat: A, B. Nice to have: C")."""
    low = baris.lower()
    pos = [low.find(m) for m in MARKER_TAMBAH]
    pos = [i for i in pos if i >= 0]
    if not pos:
        return [(baris, "wajib")]
    potong = min(pos)
    if potong == 0:
        return [(baris, "tambah")]
    return [(baris[:potong], "wajib"), (baris[potong:], "tambah")]


def extract_skills_by_class(text: str) -> dict[str, set[str]]:
    """Pisahkan kemampuan jadi 'wajib' vs 'nilai tambah'.

    Dipisahkan supaya alat tidak menyuruh siswa "belajar X" padahal X cuma
    "nice to have" di iklan.
    """
    if not text:
        return {"wajib": set(), "tambah": set()}

    wajib: set[str] = set()
    tambah: set[str] = set()
    for baris in text.splitlines():
        for bagian, kelas in _segmen(baris):
            ketemu = extract_skills(bagian)
            if kelas == "tambah":
                tambah |= ketemu
            else:
                wajib |= ketemu

    # "wajib" menang: kalau satu kemampuan disebut di dua tempat, yang wajib
    # yang dipakai supaya tidak ada kejujuran yang bocor ke sisi opsional.
    wajib -= tambah
    return {"wajib": wajib, "tambah": tambah}


def kosakata_teks() -> list[str]:
    """Daftar semua token untuk ditampilkan ke user."""
    return sorted(SKILL_TOKENS, key=str.lower)


def cek_kosakata(skill: str) -> bool:
    return canonicalize(skill) in extract_skills(skill) and skill.strip() != ""