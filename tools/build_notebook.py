"""Bangun notebook mandiri dari modul src dan requirements.txt."""

from pathlib import Path
import json
from textwrap import dedent

ROOT = Path(__file__).resolve().parents[1]
cells = []


def markdown(source):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": dedent(source).strip().splitlines(True)})


def code(source):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": dedent(source).strip().splitlines(True)})


markdown("""
# Pencarian Foto Acara

Gunakan akun Google yang memiliki akses ke foto. Masukkan tautan folder melalui form. Foto sumber tetap utuh. Periksa ketentuan penggunaan bobot model dan izin pemrosesan foto sebelum menjalankan sel.

Jalankan sel berurutan. Sel review menyediakan pilihan manual dan tombol simpan. Skor adalah kemiripan, bukan probabilitas.
""")
code("""
import subprocess, sys
packages = REPLACE_PACKAGES
subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *packages])
""".replace("REPLACE_PACKAGES", repr([line.strip() for line in
    (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.startswith("#")])))

modules = {str(path.relative_to(ROOT / "src")).replace("\\", "/"): path.read_text(encoding="utf-8")
           for path in sorted((ROOT / "src" / "pencarian_foto").glob("*.py"))}
markdown("## Muat modul notebook")
code("""
from pathlib import Path
import sys
sources = REPLACE_SOURCES
runtime = Path("/content/pencarian_foto_runtime")
for relative, source in sources.items():
    path = runtime / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
sys.path.insert(0, str(runtime))
""".replace("REPLACE_SOURCES", repr(modules)))
markdown("""
## Masukkan folder

Tautan hasil dan sesi menunjuk folder induk yang dapat ditulisi dan berada di luar sumber. Jika kosong, hasil dibuat di My Drive dan sesi di induk hasil. Untuk melanjutkan, isi tautan sesi lama. Konfigurasi sesi lama akan digunakan.

Model CVLFace dan detektor memiliki ketentuan penggunaan tersendiri. Tinjau [CVLFace](https://github.com/mk-minchul/CVLface), [AdaFace](https://github.com/mk-minchul/AdaFace), dan [InsightFace](https://github.com/deepinsight/insightface) sebelum menyetujui. Model CVLFace memuat kode dari repositori model Hugging Face.
""")
code('''
EVENT_FOLDER_URL = "" #@param {type:"string"}
REFERENCE_FOLDER_URL = "" #@param {type:"string"}
OUTPUT_PARENT_URL = "" #@param {type:"string"}
SESSION_PARENT_URL = "" #@param {type:"string"}
RESUME_SESSION_URL = "" #@param {type:"string"}
INCLUDE_SUBFOLDERS = True #@param {type:"boolean"}
MODEL = "auto" #@param ["auto", "cvlface_kprpe", "adaface_ir101"]
DETECTION_SIZE = 1024 #@param {type:"integer"}
TILE_SIZE = 0 #@param {type:"integer"}
HORIZONTAL_FLIP = False #@param {type:"boolean"}
HIGH_THRESHOLD = 0.7 #@param {type:"number"}
LOW_THRESHOLD = 0.35 #@param {type:"number"}
DETECTOR_ONNX_PATH = "" #@param {type:"string"}
APPROVE_MODEL_TERMS = False #@param {type:"boolean"}
''')
markdown("## Hubungkan akun dan periksa referensi")
code("""
from google.colab import output
output.enable_custom_widget_manager()
from pencarian_foto.drive import colab_drive
drive = colab_drive()
""")
code("""
from pencarian_foto.recognition import detector_file
from pencarian_foto.detection import SCRFD
from pencarian_foto.workflow import reference_preview
if not APPROVE_MODEL_TERMS:
    raise ValueError("Tinjau ketentuan model dan aktifkan persetujuan di form.")
if not RESUME_SESSION_URL:
    detector_path, _ = detector_file("/content/pencarian-models", DETECTOR_ONNX_PATH)
    preview_detector = SCRFD(detector_path, size=DETECTION_SIZE)
    reference_preview(drive, REFERENCE_FOLDER_URL, preview_detector)
""")
markdown("""
Jika foto referensi memuat beberapa wajah, isi pilihan dengan ID foto dan indeks wajah yang ditampilkan. Indeks dimulai dari 0. Foto dengan satu wajah dapat dibiarkan tanpa pilihan.
""")
code("""
pilihan_referensi = {}  # Contoh bentuk {"ID_FOTO": 0}
""")
markdown("## Siapkan atau lanjutkan sesi")
code("""
from pencarian_foto.workflow import initialize, estimate, runtime_report
session, detector, recognizer, references = initialize(
    drive, EVENT_FOLDER_URL, REFERENCE_FOLDER_URL, OUTPUT_PARENT_URL,
    SESSION_PARENT_URL, RESUME_SESSION_URL, INCLUDE_SUBFOLDERS, MODEL,
    DETECTION_SIZE, TILE_SIZE, HIGH_THRESHOLD, LOW_THRESHOLD,
    APPROVE_MODEL_TERMS, DETECTOR_ONNX_PATH, pilihan_referensi, HORIZONTAL_FLIP)
print("Model:", recognizer.name)
print("Folder sesi:", "https://drive.google.com/drive/folders/" + session.folder_id)
print("Jumlah referensi:", len(references))
print(runtime_report(session))
""")
code("""
estimate(drive, session, detector, recognizer, references)
""")
markdown("## Pindai foto\n\nPemindaian menyimpan checkpoint setiap 20 foto. Jika runtime terputus, masukkan tautan sesi di form dan jalankan kembali dari awal.")
code("""
from pencarian_foto.pipeline import scan, classified
from collections import Counter
import time
def progress(i, total, status):
    global scan_started
    if i == 1:
        scan_started = time.monotonic()
    if i == 1 or i % 25 == 0 or i == total:
        elapsed = time.monotonic() - scan_started
        remaining = elapsed / i * (total - i)
        print(f"{i}/{total} · {status} · {elapsed:.0f}s · sisa ~{remaining:.0f}s")
scan_start = time.monotonic()
bytes_start = drive.bytes_read
raw_rows = scan(drive, session, detector, recognizer, references, progress)
rows = classified(session, raw_rows)
print(Counter(row["status"] for row in rows.values()))
from pencarian_foto.pipeline import now
session.save("scan_stats", [{"recorded": now(), "seconds": time.monotonic() - scan_start,
                            "downloaded_bytes": drive.bytes_read - bytes_start}])
""")
markdown("## Pemindaian ulang opsional\n\nGunakan ukuran lebih besar untuk foto tanpa wajah, gagal, dan perlu review. Langkah ini dapat memakan waktu lebih lama.")
code("""
RESCAN_DIFFICULT = False #@param {type:"boolean"}
RESCAN_SIZE = 1536 #@param {type:"integer"}
RESCAN_TILE_SIZE = 1024 #@param {type:"integer"}
if RESCAN_DIFFICULT:
    from pencarian_foto.pipeline import rescan_difficult
    raw_rows = rescan_difficult(drive, session, detector, recognizer, references,
                               raw_rows, RESCAN_SIZE, RESCAN_TILE_SIZE, progress)
    rows = classified(session, raw_rows)
    print(Counter(row["status"] for row in rows.values()))
""")
markdown("""
## Evaluasi opsional

Buat template CSV di folder sesi, isi label 1 untuk foto target dan 0 untuk bukan target. Isi split dengan calibration atau evaluation. Pisahkan foto yang hampir identik ke kelompok yang sama. Unggah CSV yang sudah diisi ke Drive dan masukkan tautannya. Lakukan evaluasi pada sampel representatif. Ambang yakin hanya aktif bila batas bawah interval presisi evaluasi memenuhi sasaran 99%.
""")
code("""
CREATE_LABEL_TEMPLATE = False #@param {type:"boolean"}
if CREATE_LABEL_TEMPLATE:
    from pencarian_foto.evaluation import label_template
    template = drive.write_bytes(session.folder_id, "template-label.csv",
                                 label_template(raw_rows), "text/csv")
    print("https://drive.google.com/file/d/" + template["id"] + "/view")
""")
code("""
LABELS_CSV_URL = "" #@param {type:"string"}
if LABELS_CSV_URL:
    from pencarian_foto.evaluation import evaluate_session
    report = evaluate_session(session, raw_rows, drive.read(drive.register_link(LABELS_CSV_URL)),
                              low=session.manifest["config"]["low"])
    print(report)
    rows = classified(session, raw_rows)
""")
markdown("Perbandingan opsional memakai label calibration saja. Kandidat berjalan di CPU agar tidak memenuhi memori GPU. Untuk memakai hasil pilihan, buat sesi baru dengan model dan pilihan flip yang diinginkan.")
code("""
COMPARE_CANDIDATE = False #@param {type:"boolean"}
COMPARISON_MODEL = "adaface_ir101" #@param ["cvlface_kprpe", "adaface_ir101"]
COMPARISON_FLIP = False #@param {type:"boolean"}
COMPARISON_DETECTION_SIZE = 1024 #@param {type:"integer"}
COMPARISON_TILE_SIZE = 0 #@param {type:"integer"}
if COMPARE_CANDIDATE:
    if not LABELS_CSV_URL:
        raise ValueError("Masukkan tautan CSV label terlebih dahulu.")
    from pencarian_foto.evaluation import compare_candidate
    comparison = compare_candidate(drive, session, detector, raw_rows,
        drive.read(drive.register_link(LABELS_CSV_URL)), COMPARISON_MODEL, COMPARISON_FLIP,
        COMPARISON_DETECTION_SIZE, COMPARISON_TILE_SIZE)
    print(comparison)
""")
markdown("""
## Tinjau dan pilih

Gunakan pilihan kategori untuk memeriksa foto. Semua foto dapat dipilih secara manual, termasuk foto tanpa deteksi. Tekan **Simpan pilihan** setelah selesai.
""")
code("""
from pencarian_foto.review import show_review
selected, review_state = show_review(drive, session, rows)
""")
code("""
if LABELS_CSV_URL and review_state["saved"]:
    from pencarian_foto.evaluation import evaluate_selection
    print(evaluate_selection(session, raw_rows, selected,
        drive.read(drive.register_link(LABELS_CSV_URL)), session.manifest["config"]["low"]))
""")
markdown("## Salin hasil ke Drive\n\nAktifkan ekspor setelah pilihan disimpan. Pengulangan memeriksa salinan yang sudah ada.")
code("""
EXPORT_SELECTED = False #@param {type:"boolean"}
if EXPORT_SELECTED:
    if not review_state["saved"]:
        raise ValueError("Simpan pilihan terlebih dahulu pada bagian review.")
    from pencarian_foto.pipeline import export
    folder, results = export(drive, session, selected, rows, progress)
    print("https://drive.google.com/drive/folders/" + folder["id"])
    print(Counter(row["status"] for row in results))
""")

notebook = {"nbformat": 4, "nbformat_minor": 5, "metadata": {
    "colab": {"name": "pencarian_foto.ipynb"}, "kernelspec": {
        "display_name": "Python 3", "language": "python", "name": "python3"}},
    "cells": [dict(cell, id=f"cell-{i:03}") for i, cell in enumerate(cells)]}
target = ROOT / "notebooks" / "pencarian_foto_lanjutan.ipynb"
target.parent.mkdir(exist_ok=True)
notebook["metadata"]["colab"]["name"] = target.name
target.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(target)

from build_simple import build_simple
build_simple(ROOT, modules)
