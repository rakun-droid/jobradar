"""Tes kosakata & perbandingan kemampuan (diporting dari career-ops, MIT)."""

from jobradar.kesenjangan import bandingkan, catatan_honest
from jobradar.kosakata import (
    BANNED_AS_SKILL,
    CANONICAL,
    extract_skills,
    extract_skills_by_class,
)

PROFIL = {
    "skill": ["bengkel", "gambar teknik", "las", "perawatan mesin", "AutoCAD",
              "Python", "ESP32"],
    "nama": {"jurusan": "SMK Teknik Mesin"},
}


def test_ekstraksi_mengenali_bahasa_indonesia_dan_inggris():
    s = extract_skills("Menguasai las, bengkel, perawatan mesin, dan PLC dasar")
    assert "Pengelasan" in s and "Bengkel" in s and "Perawatan mesin" in s
    assert "PLC" in s


def test_kata_payung_tidak_dihitung_sebagai_kemampuan():
    """'mesin' sendirian bukan bukti tahu CNC/bubut/bearing."""
    s = extract_skills("mencari teknisi mesin untuk mesin produksi")
    assert not ({"Mesin", "Teknik mesin", "Mekanik"} & s), \
        "kata payung tidak boleh jadi kemampuan"


def test_ejaan_berbeda_satu_nama():
    assert extract_skills("las") == extract_skills("welding") == {"Pengelasan"}
    assert extract_skills("HuggingFace") == extract_skills("Hugging Face")
    assert extract_skills("perawatan") == {"Perawatan mesin"}


def test_tidak_ada_alias_payung_ke_teknologi():
    """'cloud' tidak boleh berarti AWS/GCP."""
    assert not ({"AWS", "GCP", "Azure"} & extract_skills("cloud experience"))


def test_nice_to_have_dipisahkan_dari_syarat():
    jd = ("Syarat: AutoCAD, bengkel, perawatan mesin, PLC dasar. "
          "Nice to have: Python, ESP32, sensor getaran.")
    b = extract_skills_by_class(jd)
    assert "AutoCAD" in b["wajib"] and "Bengkel" in b["wajib"]
    assert "Python" in b["tambah"] and "PLC" in b["wajib"]
    # yang wajib menang kalau disebut dua tempat
    assert "PLC" not in b["tambah"]


def test_penanda_nilai_tambah_hanya_mengikuti_segmennya():
    """Satu baris berisi 'Syarat: A, B. Nice to have: C' → A,B wajib."""
    b = extract_skills_by_class("Syarat: AutoCAD, bengkel. Nice to have: Python.")
    assert "AutoCAD" in b["wajib"] and "Python" in b["tambah"]
    assert "Python" not in b["wajib"]


def test_bandingkan_menemukan_yang_kurang():
    jd = "Syarat: gambar teknik, AutoCAD, bengkel, perawatan mesin, PLC dasar. Pengalaman 1 tahun."
    k = bandingkan(jd, PROFIL)
    assert "PLC" in k.kurang_wajib
    assert "AutoCAD" in k.punya
    assert k.jumlah_diminta > 0


def test_hanya_yang_tertulis_dianggap_punya():
    """Alat tidak boleh bilang kamu sudah punya sesuatu yang belum ditulis."""
    jd = "Syarat: SolidWorks, CATIA, CNC turning, Siemens NX."
    k = bandingkan(jd, PROFIL)
    assert k.punya == []           # tidak ada satu pun yang tertera di profil
    assert "SolidWorks" in k.kurang_wajib
    assert len(k.kurang_wajib) == 4


def test_persen_tidak_melebihi_100():
    jd = "Syarat: AutoCAD, bengkel. Nice to have: Python, ESP32."
    k = bandingkan(jd, PROFIL)
    assert 0 <= k.persen_cocok <= 100


def test_tanpa_baris_kemampuan_persen_100_dan_pesan_jujur():
    k = bandingkan("", PROFIL)
    assert k.persen_cocok == 100


def test_catatan_honest_sebut_yang_kurang():
    k = bandingkan("Syarat: PLC, SolidWorks, AutoCAD", PROFIL)
    teks = " ".join(catatan_honest(k)).lower()
    assert "plc" in teks and "solidworks" in teks


def test_profil_kosong_tidak_crash():
    k = bandingkan("Syarat: AutoCAD", {})
    assert k.punya == [] and "AutoCAD" in k.kurang_wajib
