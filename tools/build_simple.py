"""Notebook utama dengan satu alur yang menunggu pilihan pengguna."""

import json
from textwrap import dedent


def build_simple(root, modules):
    def markdown(text):
        return {"cell_type": "markdown", "metadata": {}, "source": dedent(text).strip().splitlines(True)}

    def code(text):
        return {"cell_type": "code", "metadata": {"cellView": "form"}, "execution_count": None,
                "outputs": [], "source": dedent(text).strip().splitlines(True)}

    packages = [line.strip() for line in (root / "requirements.txt").read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.startswith("#")]
    cells = [
        markdown("""
# Pencarian Foto Acara

Isi tautan folder acara dan folder referensi, lalu pilih **Runtime → Run all**. Notebook akan menunggu saat Anda perlu memilih wajah.

Gunakan foto yang diizinkan. Periksa ketentuan [InsightFace](https://github.com/deepinsight/insightface/blob/master/python-package/README.md#license) dan [AdaFace](https://github.com/mk-minchul/AdaFace#license) sebelum menyetujui penggunaan model.
"""),
        code("""
#@title Tautan Google Drive
link_foto_acara = "" #@param {type:"string"}
link_foto_referensi = "" #@param {type:"string"}
link_sesi_lama = "" #@param {type:"string"}
izin_model = False #@param {type:"boolean"}
"""),
        markdown("""
## Jalankan pencarian

Tautan sesi lama hanya diperlukan untuk melanjutkan sesi. Pada grid referensi, setiap wajah memiliki nomor. Centang wajah yang digunakan dan pilih identitas yang sama untuk orang yang sama. Foto hasil dikelompokkan menurut kombinasi identitas. Nama berkas asli dipertahankan.
"""),
        code("""
#@title Jalankan alur pencarian
from pathlib import Path
import sys
sources = REPLACE_SOURCES
packages = REPLACE_PACKAGES
runtime = Path("/content/pencarian_foto_runtime")
for relative, source in sources.items():
    path = runtime / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
sys.path.insert(0, str(runtime))

def jalankan():
    from pencarian_foto.multi_app import ask_link, run_multi
    if not izin_model:
        answer = input("Setelah membaca ketentuan model, ketik SETUJU untuk lanjut, atau kosong untuk batal: ")
        if answer.strip().upper() != "SETUJU":
            print("Dibatalkan.")
            return
    acara, referensi, sesi = link_foto_acara, link_foto_referensi, link_sesi_lama
    if sesi.strip():
        sesi = ask_link(sesi, "Masukkan tautan sesi lama")
        if not sesi:
            return
    else:
        acara = ask_link(acara, "Masukkan tautan folder foto acara")
        if not acara:
            return
        referensi = ask_link(referensi, "Masukkan tautan folder referensi")
        if not referensi:
            return
    import subprocess
    print("Menyiapkan kebutuhan notebook.")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *packages])
    run_multi(acara, referensi, sesi, True)

try:
    jalankan()
except KeyboardInterrupt:
    print("Dihentikan. Gunakan tautan sesi untuk melanjutkan bila tersedia.")
except Exception as exc:
    print("Pencarian berhenti:", str(exc))
    print("Periksa tautan, akses Drive, atau pesan di atas. Jalankan kembali setelah diperbaiki.")
""".replace("REPLACE_SOURCES", repr(modules)).replace("REPLACE_PACKAGES", repr(packages))),
    ]
    notebook = {"nbformat": 4, "nbformat_minor": 5, "metadata": {
        "colab": {"name": "pencarian_foto.ipynb"}, "kernelspec": {
            "display_name": "Python 3", "language": "python", "name": "python3"}},
        "cells": [dict(cell, id=f"cell-{i:03}") for i, cell in enumerate(cells)]}
    target = root / "notebooks" / "pencarian_foto.ipynb"
    target.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(target)
