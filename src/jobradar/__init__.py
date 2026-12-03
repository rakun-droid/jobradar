"""JobRadar — cari lowongan kerja yang ASLI, bukan yang palsu.

Modul inti: struktur data Job + pendeteksi lowongan palsu/penipuan.

Dibuat untuk pelajar SMK Teknik Mesin yang ingin masuk ke dunia AI + mesin.
Tanpa dependency eksternal: hanya memakai Python standard library.
"""

from .models import Job
from .legitimacy import analyze, Verdict, Flag

__version__ = "0.1.0"
__all__ = ["Job", "analyze", "Verdict", "Flag"]