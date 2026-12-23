"""Alur Colab tunggal dengan jeda untuk pilihan pengguna."""

from .links import drive_id


def ask_link(value, prompt):
    while True:
        value = value.strip()
        if value:
            try:
                drive_id(value)
                return value
            except ValueError as exc:
                print(exc)
        value = input(prompt + " (kosong untuk batal): ")
        if not value.strip():
            return None


def run_multi(event_url, reference_url, resume_url, approved):
    from google.colab import output
    from .drive import colab_drive
    from .multi import prepare_multi, finish_multi, scan_multi, export_multi
    from .colab_ui import pick_references, review_multi
    from .workflow import runtime_report
    from collections import Counter

    if not approved:
        answer = input("Setelah membaca ketentuan model, ketik SETUJU untuk lanjut, atau kosong untuk batal: ")
        if answer.strip().upper() != "SETUJU":
            print("Dibatalkan.")
            return
    if resume_url.strip():
        resume_url = ask_link(resume_url, "Masukkan tautan sesi lama")
        if not resume_url:
            return
    else:
        event_url = ask_link(event_url, "Masukkan tautan folder foto acara")
        if not event_url:
            return
        reference_url = ask_link(reference_url, "Masukkan tautan folder referensi")
        if not reference_url:
            return
    output.enable_custom_widget_manager()
    drive = colab_drive()
    print("Menyiapkan model dan mendeteksi wajah referensi. Mohon tunggu.")
    prepared = prepare_multi(drive, event_url, reference_url, resume_url)
    selection = None
    if not prepared["session"]:
        print("Pilih wajah yang dipakai. Beri label identitas yang sama untuk orang yang sama.")
        selection = pick_references(drive, prepared["candidates"])
        if selection is None:
            print("Dibatalkan.")
            return
    session, groups = finish_multi(drive, prepared, selection)
    print("Tautan sesi untuk melanjutkan:", "https://drive.google.com/drive/folders/" + session.folder_id)
    runtime_report(session)
    def progress(i, total, status):
        if i == 1 or i % 25 == 0 or i == total:
            print(f"Pemindaian {i}/{total} · {status}")
    rows = scan_multi(drive, session, prepared["detector"], prepared["recognizer"], groups, progress)
    print("Foto dipindai:", len(rows), "· gagal:", sum(r["status"] == "failed" for r in rows.values()))
    selected = review_multi(drive, session, rows)
    if selected is None:
        print("Review dihentikan. Sesi dapat dilanjutkan melalui tautan sesi.")
        return
    if not any(selected.values()):
        print("Tidak ada foto terpilih untuk disalin.")
        return
    root, results = export_multi(drive, session, rows, selected, progress)
    print("Folder hasil:", "https://drive.google.com/drive/folders/" + root["id"])
    print("Ringkasan:", dict(Counter(r["status"] for r in results)))
