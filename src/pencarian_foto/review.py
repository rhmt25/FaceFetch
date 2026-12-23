"""Peninjauan halaman kecil di notebook Colab."""

from .pipeline import now
from .images import thumbnail


def show_review(drive, session, rows):
    import ipywidgets as w
    from IPython.display import display, clear_output

    saved = session.records("selection")
    if saved:
        snapshot = max(saved, key=lambda r: r["recorded"])
        selected = {ident for ident in snapshot["ids"] if ident in rows
                    and snapshot.get("revisions", {}).get(ident) == rows[ident]["revision"]}
    else:
        selected = {ident for ident, row in rows.items() if row["status"] == "confident"}
    state = {"page": 0, "saved": bool(saved)}
    filter_box = w.Dropdown(options=[("Semua", "all"), ("Yakin", "confident"),
        ("Perlu review", "review"), ("Tidak cocok", "unmatched"),
        ("Tanpa wajah", "no_face"), ("Gagal", "failed")], value="review")
    prev, next_button = w.Button(description="Sebelumnya"), w.Button(description="Berikutnya")
    save = w.Button(description="Simpan pilihan", button_style="success")
    out = w.Output()
    info = w.Label()
    page_size = 6

    def render(*args):
        ids = sorted((i for i, r in rows.items()
                      if filter_box.value == "all" or r["status"] == filter_box.value),
                     key=lambda i: (-(rows[i].get("score") if rows[i].get("score") is not None
                                      else -2), rows[i]["name"], i))
        pages = max(1, (len(ids) + page_size - 1) // page_size)
        state["page"] = min(max(0, state["page"]), pages - 1)
        info.value = f"Halaman {state['page'] + 1}/{pages} · Terpilih {len(selected)}"
        prev.disabled = state["page"] == 0
        next_button.disabled = state["page"] == pages - 1
        with out:
            clear_output(wait=True)
            for ident in ids[state["page"] * page_size:(state["page"] + 1) * page_size]:
                row = rows[ident]
                try:
                    display(w.Image(value=thumbnail(drive.read(ident), box=row.get("box")), format="jpeg"))
                except Exception as exc:
                    print("Pratinjau gagal:", str(exc)[:120])
                score = row.get("score")
                box = w.Checkbox(value=ident in selected, description=(
                    f"{row['name']} · {row['status']} · " + (f"{score:.3f}" if score is not None else "—")))
                def change(change, ident=ident):
                    if change["new"]:
                        selected.add(ident)
                    else:
                        selected.discard(ident)
                    state["saved"] = False
                    info.value = info.value.split(" · ")[0] + f" · Terpilih {len(selected)}"
                box.observe(change, names="value")
                display(box)

    def move(delta):
        state["page"] += delta
        render()

    def persist(*args):
        session.save("selection", [{"ids": sorted(selected), "recorded": now(),
            "revisions": {i: rows[i]["revision"] for i in selected}}])
        state["saved"] = True
        info.value = info.value.split(" · ")[0] + f" · Tersimpan {len(selected)}"

    def reset(*args):
        state["page"] = 0
        render()

    prev.on_click(lambda _: move(-1))
    next_button.on_click(lambda _: move(1))
    save.on_click(persist)
    filter_box.observe(reset, names="value")
    display(w.VBox([filter_box, w.HBox([prev, next_button, save]), info, out]))
    render()
    return selected, state


def choose_references(drive, folder_url, detector):
    import ipywidgets as w
    from IPython.display import display
    from PIL import ImageDraw
    from .images import decode

    folder = drive.folder(folder_url)
    files = sorted(drive.photos(folder["id"], recursive=False), key=lambda x: x["id"])
    if not 3 <= len(files) <= 5:
        raise ValueError("Folder referensi harus berisi 3–5 foto.")
    choices, controls = {}, {}
    state = {"ready": True}
    for item in files:
        image = decode(drive.read(item["id"]))
        faces = sorted(detector.detect(image), key=lambda f: (f["box"][0], f["box"][1]))
        if not faces:
            raise ValueError("Tidak ada wajah pada referensi: " + item["name"])
        if len(faces) == 1:
            choices[item["id"]] = 0
            continue
        state["ready"] = False
        draw = ImageDraw.Draw(image)
        for index, face in enumerate(faces):
            draw.rectangle(face["box"], outline="lime", width=max(2, image.width // 250))
            draw.text((face["box"][0], face["box"][1]), str(index), fill="yellow",
                      stroke_width=2, stroke_fill="black")
        print("Pilih wajah target pada", item["name"])
        image.thumbnail((600, 450))
        display(image)
        control = w.Dropdown(options=[("Pilih wajah", None)] +
                             [(f"Wajah {i}", i) for i in range(len(faces))])
        controls[item["id"]] = control
        display(control)
    if controls:
        button = w.Button(description="Konfirmasi wajah", button_style="success")
        message = w.Label()
        def invalidate(_):
            state["ready"] = False
            message.value = "Konfirmasi pilihan wajah."
        for control in controls.values():
            control.observe(invalidate, names="value")
        def confirm(_):
            if any(control.value is None for control in controls.values()):
                message.value = "Pilih wajah pada setiap foto."
                return
            choices.update({ident: control.value for ident, control in controls.items()})
            state["ready"] = True
            message.value = "Referensi siap."
        button.on_click(confirm)
        display(w.HBox([button, message]))
    else:
        print("Semua referensi berisi satu wajah.")
    return choices, state


def show_export(drive, session, selected, state, rows):
    import ipywidgets as w
    from IPython.display import display, clear_output
    from .pipeline import export
    from collections import Counter

    button = w.Button(description="Salin pilihan ke Drive", button_style="success")
    out = w.Output()
    def run(_):
        with out:
            clear_output(wait=True)
            if not state["saved"]:
                print("Simpan pilihan pada bagian review terlebih dahulu.")
                return
            if not selected:
                print("Belum ada foto yang dipilih.")
                return
            button.disabled = True
            try:
                folder, results = export(drive, session, selected, rows)
                print("Folder hasil: https://drive.google.com/drive/folders/" + folder["id"])
                print(dict(Counter(row["status"] for row in results)))
            finally:
                button.disabled = False
    button.on_click(run)
    display(button, out)
