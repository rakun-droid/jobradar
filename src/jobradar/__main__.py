"""Jalankan modul sebagai perintah: `python -m jobradar search …`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())