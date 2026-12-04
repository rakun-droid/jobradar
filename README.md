# JobRadar

**Cari lowongan kerja yang ASLI — bukan yang palsu.**

Dibuat oleh pelajar **SMK Teknik Mesin** yang menyukai AI & otomasi, untuk pelajar lain
yang takut kena lowongan palsu, penipuan biaya, dan "kerja dari rumah hasil jutaan".

Tanpa dependency eksternal — cukup **Python 3.11+** (memakai standard library saja).

---


## Logika "apa yang kurang dari kamu" (diporting dari repo 86k bintang)

Modul `kosakata.py` dan `kesenjangan.py` diambil dari
**[career-ops-hq/career-ops](https://github.com/career-ops-hq/career-ops)**
(MIT © Santiago Fernández de Valderrama) — khususnya `skill-extract.mjs` dan
`jd-skill-gap.mjs` yang di sana dirancang **zero-LLM** (aturan saja, tanpa API
key), jadi cocok untuk komputer sekolah.

Yang dipelajari dari sana dan **dijaga** di sini:

1. **Tidak ada alias "payung"** — kata mereka: *"cloud must never count as
   knowing AWS/GCP/Azure"*. Padanan Indonesianya: "mesin" tidak otomatis
   berarti CNC/bubut/bearing, dan "mekanik" tidak sama dengan "teknisi".
   Menyamakannya akan membuat alat bilang kamu sudah punya sesuatu yang belum
   kamu punya — itu lebih bahaya daripada diam.
2. **Ejaan berbeda harus dikenali** ("HuggingFace" = "Hugging Face", "las" =
   "welding", "perawatan" = "perawatan mesin").
3. **Kode yang menabrak kata sehari-hari dibuang** (mereka membuang `CSM`
   karena di iklan lebih sering berarti Customer Success Manager; di sini
   "mesin", "teknik", "mekanik" tidak dihitung kemampuan).
4. **Alat hanya melaporkan, tidak pernah mengklaim** — tidak ada kemampuan yang
   otomatis "ditambahkan" ke profil.

Yang TIDAK bisa diambil: bagian AI-nya (menyusun CV, surat lamaran, persiapan
wawancara) butuh API key berbayar + Claude Code/Gemini CLI, dan kosakata aslinya
fokus teknis (JavaScript/React/Kubernetes). Jadi di sini kosakata diperluas ke
**teknik mesin / bengkel / Indonesia**, plus aturan batas-kata untuk pencocokan
kata kunci.


## Kenapa alat ini ada

Di internet, khususnya Indonesia, lowongan palsu bertebaran:
"Kerja dari rumah, tanpa pengalaman, hasil jutaan per minggu, langsung daftar".
Modusnya mulai dari minta biaya pendaftaran, minta scan KTP + rekening, sampai
yang mengarah ke MLM, robot trading, atau judi online.

Alat pencari kerja biasa tidak bisa membedakan itu. JobRadar justru menilai
**kredibilitas** setiap lowongan lebih dulu, lalu baru menilai kecocokannya
dengan profil Anda.

## Aturan perak

> **Perusahaan yang sah MEMBAYAR Anda. Anda tidak pernah membayar perusahaan.**

Semua aturan penilaian adalah turunan aturan itu.

## Cara pakai

```bash
cd jobradar
export PYTHONPATH=src

# cari lowongan teknik/mesin
python -m jobradar search mechanical

# cari lowongan remote
python -m jobradar search remote python -s remotive

# cek satu lowongan yang mencurigakan (paste teksnya)
python -m jobradar check "kerja dari rumah gaji besar tanpa pengalaman kirim biaya pendaftaran"

# hasilkan laporan Markdown buat dikirim ke guru/ortu
python -m jobradar search maintenance --md laporan.md
```

Atau pasang:

```bash
pip install -e .
jobradar search mechanical
```

## Contoh hasil

```
🚫 Full-Stack Developer
    perusahaan : ...         Asal: remotive | umur: 4 hari
    KEAHILAN  : BERBAHAYA   (18/100)   COCOK: 62/100
    🚩 alasan ditolak / bahaya:
       - Pelamar diminta mengirim uang (biaya/DP/deposit) sebelum diterima (skor -45)
       - Meminta OTP/PIN/CVV — TIDAK PERNAH dibutuhkan untuk melamar kerja (skor -32)
    🔗 ...
```

## Cara kerja

1. **Ambil** lowongan dari sumber kurator (`remotive`, `arbeitnow`) — API umum, tanpa API key.
2. **Nilai kredibilitas** (0–100) dengan ~20 aturan: minta uang, minta OTP/KTP/rekening,
   email gratis, link pendek, MLM, gaji tidak realistis, tanpa wawancara, industri judi/crypto, dll.
3. **Nilai kecocokan** (0–100) terhadap `profile.toml` — role, skill, level pemula/magang.
4. **Tolak** yang skor kredibilitas < 50 secara otomatis, lalu **urutkan** sisanya.

| Skor kredibilitas | Arti |
|---|---|
| 80–100 ✅ | AMAN — boleh lamar |
| 50–79 ⚠️ | WASPADA — cek manual: alamat kantor, NPWP, website resmi |
| 0–49 🚫 | BERBAHAYA — jangan lamar |

## Cek dulu sebelum melamar (cepat)

- Apakah diminta **membayar**? → penipuan, pulang.
- Apakah alamat email perusahaan **domain sendiri**? Kalau masih `@gmail.com`, hati-hati.
- Apakah ada **alamat kantor fisik** dan bisa diverifikasi di peta?
- Apakah prosesnya masuk akal: lamar → tes → wawancara → penawaran?
- Apakah gaji masuk akal untuk tingkat pemula? (kerja tanpa pengalaman + "jutaan" = palsu)

## Struktur

```
src/jobradar/
  models.py       struktur data lowongan
  legitimacy.py   ★ inti: pendeteksi lowongan palsu (~20 aturan)
  scoring.py      penilai kecocokan dengan profile.toml
  report.py       output terminal + Markdown
  sources/        Remotive, Arbeitnow
  cli.py          perintah `jobradar search …`
```

## Profil Anda

Edit `profile.toml`: role yang dicari, skill yang punya, hal yang dihindari,
dan mau remote atau tidak.

## Untuk pelajar SMK

Proyek ini sengaja dibuat **sederhana, terbaca, dan tanpa dependency** supaya:
- bisa dijalankan di komputer sekolah yang kuno,
- bisa dibaca dan dipahami dalam 10 menit,
- punya tes (`pytest tests/`) supaya jujur kode itu benar.

Kalau Anda juga anak mesin: instinct Anda soal getaran, bearing, dan kondisi mesin
adalah nilai tambah. Di industri, orang yang bisa bahasa mesin **dan** bahasa
data sedang dicari — dan itu posisi yang jauh lebih aman daripada pilih salah satu.

## Lisensi

MIT.

## Opsi baru

```
search ... --gap --limit-gap 6   # tampilkan "apa yang kurang dari kamu"
check "teks lowongan" --gap     # periksa satu lowongan + kekurangannya
kosakata --cari laser           # daftar kemampuan yang dikenali
```
