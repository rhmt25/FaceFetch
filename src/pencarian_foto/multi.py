"""Pencarian beberapa identitas dan pengelompokan berdasarkan kombinasi."""

from .matching import similarity
from .session import revision, Session, fingerprint
from .pipeline import now, latest, outside_source
from .images import decode


def group_label(index):
    result = ""
    index += 1
    while index:
        index, remainder = divmod(index - 1, 26)
        result = chr(65 + remainder) + result
    return result


def cluster(candidates, threshold=.65):
    """Usulan kelompok berdasarkan kemiripan setiap pasangan wajah."""
    groups = []
    for face in candidates:
        compatible = [i for i, group in enumerate(groups)
                      if all(similarity(x["vector"], face["vector"]) >= threshold for x in group)]
        index = max(compatible, key=lambda i: min(similarity(x["vector"], face["vector"])
                    for x in groups[i])) if compatible else len(groups)
        if index == len(groups):
            groups.append([])
        groups[index].append(face)
        face["suggested"] = group_label(index)
    return [group_label(i) for i in range(len(groups))]


def reference_candidates(drive, folder, detector, recognizer):
    files = sorted(drive.photos(folder, recursive=False), key=lambda x: x["id"])
    if not files:
        raise ValueError("Folder referensi tidak berisi foto.")
    candidates = []
    for item in files:
        image = decode(drive.read(item["id"]))
        faces = sorted(detector.detect(image), key=lambda x: (x["box"][0], x["box"][1]))
        for face in faces:
            candidates.append({"number": len(candidates) + 1, "file_id": item["id"],
                "revision": list(revision(item)), "box": face["box"],
                "vector": recognizer.embed(image, face["landmarks"])})
    if not candidates:
        raise ValueError("Tidak ada wajah yang terdeteksi pada folder referensi.")
    return candidates


def reference_groups(candidates, selection):
    by_number = {face["number"]: face for face in candidates}
    groups, manifest = {}, []
    for number, label in sorted(selection.items(), key=lambda x: int(x[0])):
        face = by_number[int(number)]
        if not isinstance(label, str) or not label:
            raise ValueError("Nama kelompok wajah tidak valid.")
        groups.setdefault(label, []).append(face["vector"])
        manifest.append({"number": int(number), "label": label, "file_id": face["file_id"],
                         "revision": face["revision"], "box": face["box"]})
    if not groups:
        raise ValueError("Pilih minimal satu wajah.")
    return groups, manifest


def assign_faces(vectors, groups, threshold=.5, margin=.05):
    matches = []
    for vector in vectors:
        scores = sorted(((max(similarity(vector, ref) for ref in refs), label)
                         for label, refs in groups.items()), reverse=True)
        if not scores:
            continue
        score, label = scores[0]
        gap = score - scores[1][0] if len(scores) > 1 else 2
        matches.append({"label": label if score >= threshold and gap >= margin else None,
                        "score": score, "gap": gap})
    return matches


def combination(labels):
    return tuple(sorted(set(labels), key=lambda x: (len(x), x)))


def scan_multi(drive, session, detector, recognizer, groups, progress=lambda *args: None):
    config = session.manifest["config"]
    items = list(drive.photos(config["event_id"], config["recursive"],
        exclude=[config["reference_id"], config["output_parent"], session.folder_id]))
    done = latest(session.records("multi_scan"), "id")
    pending = [x for x in items if x["id"] not in done or
               done[x["id"]]["revision"] != list(revision(x)) or done[x["id"]]["status"] == "failed"]
    batch = []
    for index, item in enumerate(pending, 1):
        row = {"id": item["id"], "name": item["name"], "revision": list(revision(item)),
               "recorded": now()}
        try:
            if item.get("listing_error"):
                raise ValueError(item["listing_error"])
            image = decode(drive.read(item["id"]))
            faces = detector.detect(image, config.get("tile_size", 0))
            vectors = [recognizer.embed(image, face["landmarks"]) for face in faces]
            matches = assign_faces(vectors, groups, config["threshold"], config["margin"])
            row.update(status="done", labels=list(combination(m["label"] for m in matches if m["label"])),
                       faces=[dict(m, box=f["box"]) for m, f in zip(matches, faces)])
        except Exception as exc:
            row.update(status="failed", labels=[], faces=[], error=str(exc)[:300])
        batch.append(row)
        if len(batch) >= 20:
            session.save("multi_scan", batch)
            batch = []
        progress(index, len(pending), row["status"])
    session.save("multi_scan", batch)
    done = latest(session.records("multi_scan"), "id")
    return {item["id"]: done[item["id"]] for item in items if item["id"] in done and
            done[item["id"]]["revision"] == list(revision(item))}


def folder_name(labels):
    labels = combination(labels)
    return "Wajah " + " + ".join(labels)


def export_multi(drive, session, rows, selection, progress=lambda *args: None):
    config = session.manifest["config"]
    normalized = {ident: list(combination(labels)) for ident, labels in selection.items() if labels}
    valid_labels = set(config["labels"])
    if any(not set(labels) <= valid_labels for labels in normalized.values()):
        raise ValueError("Kelompok wajah tidak dikenal.")
    signature = fingerprint(normalized)[:12]
    name = f"hasil-foto-{session.manifest['id']}-{signature}"
    parent = config["output_parent"]
    def folder(parent_id, title):
        matches = [x for x in drive.children(parent_id)
                   if x["name"] == title and x["mimeType"] == "application/vnd.google-apps.folder"]
        if len(matches) > 1:
            raise ValueError("Folder hasil dengan nama sama ditemukan lebih dari satu kali.")
        return matches[0] if matches else drive.create_folder(parent_id, title)
    root = folder(parent, name)
    destinations, inventory, results = {}, {}, []
    previous = latest(session.records("multi_copy"), "id")
    for index, (ident, labels) in enumerate(sorted(normalized.items()), 1):
        group = tuple(labels)
        try:
            if ident not in rows:
                raise ValueError("Foto tidak ada dalam hasil pemindaian.")
            source = drive.get(ident)
            if list(revision(source)) != rows[ident]["revision"]:
                raise ValueError("Foto berubah sejak pemindaian.")
            if group not in destinations:
                destinations[group] = folder(root["id"], folder_name(group))["id"]
                inventory[group] = {x["id"]: x for x in drive.children(destinations[group])}
            available = inventory[group]
            old = previous.get(ident, {})
            target = available.get(old.get("target")) if old.get("root") == root["id"] else None
            if target and target["name"] != source["name"]:
                target = None
            if not target and source.get("md5Checksum"):
                target = next((x for x in sorted(available.values(), key=lambda x: x["id"])
                               if x["name"] == source["name"] and
                               x.get("md5Checksum") == source["md5Checksum"]), None)
            if not target and not source.get("md5Checksum") and any(
                    x["name"] == source["name"] for x in available.values()):
                raise ValueError("Salinan dengan nama sama tidak dapat dicocokkan. Periksa folder hasil.")
            created = target is None
            if created:
                target = drive.copy_photo_exact(source, destinations[group])
            available.pop(target["id"], None)
            result = {"id": ident, "target": target["id"], "status": "copied" if created else "existing"}
        except Exception as exc:
            result = {"id": ident, "status": "failed", "error": str(exc)[:300]}
        result.update(recorded=now(), root=root["id"])
        session.save("multi_copy", [result])
        results.append(result)
        progress(index, len(normalized), result["status"])
    return root, results


def prepare_multi(drive, event_url, reference_url, resume_url=""):
    from .recognition import detector_file, Recognizer
    from .detection import SCRFD
    import numpy as np

    session = None
    if resume_url:
        folder = drive.folder(resume_url, writable=True)
        session = Session.resume(drive, folder["id"])
        config = session.manifest["config"]
        if config.get("mode") != "multi":
            raise ValueError("Sesi lama bukan sesi pengelompokan banyak wajah.")
        drive.resource_keys.update(config.get("resource_keys", {}))
        event = drive.folder(config["event_id"])
        reference = drive.folder(config["reference_id"])
        drive.folder(config["output_parent"], writable=True)
    else:
        event = drive.folder(event_url)
        reference = drive.folder(reference_url)
        output = drive.folder("root", writable=True)
        if event["id"] == reference["id"] or not outside_source(drive, output["id"], event["id"]):
            raise ValueError("Folder acara, referensi, dan lokasi hasil harus terpisah.")
        config = {"mode": "multi", "event_id": event["id"], "reference_id": reference["id"],
                  "output_parent": output["id"], "recursive": True, "tile_size": 0,
                  "threshold": .5, "margin": .05}
    path, digest = detector_file("/content/pencarian-models")
    if session and digest != config["detector_sha256"]:
        raise ValueError("Bobot detektor berbeda dari sesi.")
    detector = SCRFD(path, size=1024)
    name = config["model"] if session else "adaface_ir101"
    print("Memuat model pengenalan:", name)
    recognizer = Recognizer(name, revision=config.get("model_revision"))
    recognizer.embed(np.zeros((112, 112, 3), dtype=np.uint8),
        [[38, 52], [74, 52], [56, 72], [42, 92], [71, 92]])
    candidates = reference_candidates(drive, reference["id"], detector, recognizer)
    labels = cluster(candidates)
    return {"session": session, "config": config, "detector": detector, "recognizer": recognizer,
            "candidates": candidates, "suggestions": labels, "detector_sha256": digest}


def finish_multi(drive, prepared, selection=None):
    session = prepared["session"]
    config = prepared["config"]
    candidates = prepared["candidates"]
    if session:
        selection = {str(x["number"]): x["label"] for x in config["references"]}
        groups, manifest = reference_groups(candidates, selection)
        if manifest != config["references"]:
            raise ValueError("Foto referensi berubah. Buat sesi baru.")
    else:
        groups, manifest = reference_groups(candidates, selection or {})
        config.update(references=manifest, labels=sorted(groups, key=lambda x: (len(x), x)),
                      model=prepared["recognizer"].name,
                      model_revision=prepared["recognizer"].revision,
                      detector_sha256=prepared["detector_sha256"],
                      resource_keys=dict(drive.resource_keys))
        session = Session.create(drive, config["output_parent"], config)
    return session, groups
