"""Orkestrasi pemindaian bertahap dan ekspor."""

from datetime import datetime, timezone
from .images import decode
from .matching import best_match, categorize
from .session import revision


def now():
    return datetime.now(timezone.utc).isoformat()


def latest(records, key):
    result = {}
    for row in sorted(records, key=lambda x: x.get("recorded", "")):
        result[row[key]] = row
    return result


def classified(session, rows):
    policies = session.records("policy")
    policy = max(policies, key=lambda x: x["recorded"]) if policies else session.manifest["config"]
    result = {}
    for ident, row in rows.items():
        row = dict(row)
        if row["status"] != "failed":
            status = categorize(row.get("score"), policy["high"], policy["low"])
            row["status"] = ("review" if status == "confident" and not policy.get("validated")
                             else status)
        result[ident] = row
    return result


def reference_faces(drive, folder_id, detector, recognizer, choices=None):
    choices = choices or {}
    files = sorted(drive.photos(folder_id, recursive=False), key=lambda x: x["id"])
    if not 3 <= len(files) <= 5:
        raise ValueError("Folder referensi harus berisi 3–5 foto.")
    vectors, manifest = [], []
    for item in files:
        if item.get("listing_error"):
            raise ValueError("Referensi tidak dapat dibaca: " + item["name"])
        image = decode(drive.read(item["id"]))
        faces = sorted(detector.detect(image), key=lambda f: (f["box"][0], f["box"][1]))
        if not faces:
            raise ValueError("Tidak ada wajah pada referensi: " + item["name"])
        if len(faces) > 1 and item["id"] not in choices:
            raise ValueError("Pilih indeks wajah referensi untuk " + item["name"] +
                             " melalui pilihan_referensi.")
        index = int(choices.get(item["id"], 0))
        if index < 0 or index >= len(faces):
            raise ValueError("Indeks wajah referensi tidak valid: " + item["name"])
        vectors.append(recognizer.embed(image, faces[index]["landmarks"]))
        manifest.append({"id": item["id"], "revision": list(revision(item)), "face": index})
    return vectors, manifest


def scan(drive, session, detector, recognizer, references, progress=lambda *args: None,
         checkpoint_size=20):
    config = session.manifest["config"]
    items = list(drive.photos(config["event_id"], config["recursive"],
                              exclude=[config["reference_id"], config["output_parent"], session.folder_id]))
    done = latest(session.records("scan"), "id")
    pending = [x for x in items if x["id"] not in done
               or done[x["id"]]["revision"] != list(revision(x))
               or done[x["id"]]["status"] == "failed"]
    batch = []
    for i, item in enumerate(pending, 1):
        row = {"id": item["id"], "name": item["name"], "revision": list(revision(item)),
               "recorded": now()}
        try:
            if item.get("listing_error"):
                raise ValueError(item["listing_error"])
            image = decode(drive.read(item["id"]))
            faces = detector.detect(image, config["tile_size"])
            vectors = [recognizer.embed(image, f["landmarks"]) for f in faces]
            score, index = best_match(vectors, references)
            category = categorize(score, config["high"], config["low"])
            if category == "confident" and not config.get("validated", False):
                category = "review"
            row.update(status=category, score=score, face_count=len(faces),
                       box=faces[index]["box"] if index is not None else None)
        except Exception as exc:
            row.update(status="failed", score=None, error=str(exc)[:300])
        batch.append(row)
        if len(batch) >= checkpoint_size:
            session.save("scan", batch)
            batch = []
        progress(i, len(pending), row["status"])
    session.save("scan", batch)
    all_rows = latest(session.records("scan"), "id")
    return {x["id"]: all_rows[x["id"]] for x in items if x["id"] in all_rows
            and all_rows[x["id"]]["revision"] == list(revision(x))}


def rescan_difficult(drive, session, detector, recognizer, references, rows,
                     size=1536, tile_size=1024, progress=lambda *args: None):
    from .detection import SCRFD
    harder = SCRFD(detector.path, size=size)
    config = session.manifest["config"]
    items = [r for r in rows.values() if r["status"] in ("no_face", "failed", "review")]
    batch = []
    for i, old in enumerate(items, 1):
        row = {"id": old["id"], "name": old["name"], "recorded": now(),
               "revision": old["revision"], "rescan": {"size": size, "tile_size": tile_size}}
        try:
            source = drive.get(old["id"])
            if list(revision(source)) != old["revision"]:
                raise ValueError("Foto berubah. Jalankan pemindaian utama kembali.")
            image = decode(drive.read(old["id"]))
            faces = harder.detect(image, tile_size)
            score, index = best_match([recognizer.embed(image, f["landmarks"]) for f in faces], references)
            row.update(status=categorize(score, config["high"], config["low"]),
                       score=score, face_count=len(faces),
                       box=faces[index]["box"] if index is not None else None)
        except Exception as exc:
            row.update(status="failed", score=None, error=str(exc)[:300])
        batch.append(row)
        if len(batch) >= 20:
            session.save("scan", batch)
            batch = []
        progress(i, len(items), row["status"])
    session.save("scan", batch)
    updated = latest(session.records("scan"), "id")
    return {ident: updated.get(ident, row) for ident, row in rows.items()}


def ensure_output(drive, session):
    parent = session.manifest["config"]["output_parent"]
    name = "hasil-foto-" + session.manifest["id"]
    existing = [x for x in drive.children(parent)
                if x["name"] == name and x["mimeType"] == "application/vnd.google-apps.folder"]
    if len(existing) > 1:
        raise ValueError("Nama folder hasil ganda. Periksa folder tujuan.")
    return existing[0] if existing else drive.create_folder(parent, name)


def export(drive, session, selected, scan_rows, progress=lambda *args: None):
    folder = ensure_output(drive, session)
    results = []
    for i, file_id in enumerate(sorted(set(selected)), 1):
        try:
            source = drive.get(file_id)
            if file_id not in scan_rows or list(revision(source)) != scan_rows[file_id]["revision"]:
                raise ValueError("Foto berubah atau tidak tercatat dalam hasil pemindaian.")
            target, created = drive.copy_photo(source, folder["id"], session.manifest["id"])
            row = {"id": file_id, "target": target["id"],
                   "status": "copied" if created else "existing"}
        except Exception as exc:
            row = {"id": file_id, "status": "failed", "error": str(exc)[:300]}
        row["recorded"] = now()
        session.save("copy", [row])
        results.append(row)
        progress(i, len(selected), row["status"])
    return folder, results


def outside_source(drive, destination, source):
    pending, visited = [destination], set()
    while pending:
        current = pending.pop()
        if current == source:
            return False
        if current in visited:
            continue
        visited.add(current)
        pending.extend(drive.get(current).get("parents", []))
    return True
