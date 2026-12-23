"""Persiapan dan pemulihan sesi dari form notebook."""

import time
from .drive import FOLDER
from .matching import categorize, best_match
from .pipeline import reference_faces, outside_source
from .recognition import detector_file, Recognizer
from .session import Session


def initialize(drive, event_url, reference_url, output_url, session_parent_url,
               resume_url, recursive, model, size, tile_size, high, low,
               approved, detector_path="", choices=None, flip=False):
    if not approved:
        raise ValueError("Baca ketentuan bobot dan kode model, lalu aktifkan persetujuan di form.")
    categorize(None, high, low)
    if size < 32 or size % 32 or tile_size < 0:
        raise ValueError("Ukuran deteksi harus kelipatan 32 dan ukuran bagian tidak boleh negatif.")
    previous = None
    if resume_url.strip():
        folder = drive.folder(resume_url, writable=True)
        previous = Session.resume(drive, folder["id"])
        config = previous.manifest["config"]
        drive.resource_keys.update(config.get("resource_keys", {}))
        event = drive.folder(config["event_id"])
        reference = drive.folder(config["reference_id"])
        drive.folder(config["output_parent"], writable=True)
        model = config["model"]
        size, tile_size = config["size"], config["tile_size"]
        choices = config.get("choices", {})
        flip = config.get("flip", False)
    else:
        event = drive.folder(event_url)
        reference = drive.folder(reference_url)
        if event["id"] == reference["id"]:
            raise ValueError("Folder acara dan referensi harus berbeda.")
        output = drive.folder(output_url or "root", writable=True)
        parent = drive.folder(session_parent_url or output["id"], writable=True)
        if not outside_source(drive, output["id"], event["id"]) or not outside_source(
                drive, parent["id"], event["id"]):
            raise ValueError("Lokasi hasil dan sesi harus di luar folder sumber.")
        config = {"event_id": event["id"], "reference_id": reference["id"],
                  "output_parent": output["id"], "recursive": bool(recursive),
                  "size": int(size), "tile_size": int(tile_size), "high": float(high),
                  "low": float(low), "validated": False, "choices": choices or {}, "flip": bool(flip)}
    path, digest = detector_file("/content/pencarian-models", detector_path)
    from .detection import SCRFD
    detector = SCRFD(path, size=size)
    if previous and digest != config["detector_sha256"]:
        raise ValueError("Bobot detektor berbeda dari sesi sebelumnya.")
    names = [model] if model != "auto" else ["adaface_ir101"]
    last_error = None
    for name in names:
        try:
            recognizer = Recognizer(name, revision=config.get("model_revision") if previous else None,
                                    flip=flip)
            # Uji bentuk masukan dan keluaran sebelum membaca referensi.
            import numpy as np
            sample = np.zeros((112, 112, 3), dtype=np.uint8)
            points = [[38, 52], [74, 52], [56, 72], [42, 92], [71, 92]]
            recognizer.embed(sample, points)
            break
        except Exception as exc:
            last_error = exc
            if len(names) == 1:
                raise
    else:
        raise RuntimeError("Semua model gagal diinisialisasi.") from last_error
    vectors, refs = reference_faces(drive, reference["id"], detector, recognizer, choices)
    if previous:
        if refs != config["references"]:
            raise ValueError("Referensi berubah sejak sesi dibuat. Mulai sesi baru.")
        session = previous
    else:
        config.update(model=recognizer.name, model_revision=recognizer.revision,
                      detector_sha256=digest, references=refs,
                      resource_keys=dict(drive.resource_keys))
        session = Session.create(drive, parent["id"], config)
    return session, detector, recognizer, vectors


def estimate(drive, session, detector, recognizer, vectors, count=5):
    config = session.manifest["config"]
    items = list(drive.photos(config["event_id"], config["recursive"],
                              exclude=[config["reference_id"], config["output_parent"], session.folder_id]))
    durations, errors = [], 0
    items.sort(key=lambda x: x["id"])
    sample = [items[round(i * (len(items) - 1) / max(1, min(count, len(items)) - 1))]
              for i in range(min(count, len(items)))]
    for item in sample:
        start = time.monotonic()
        try:
            from .images import decode
            image = decode(drive.read(item["id"]))
            faces = detector.detect(image, config["tile_size"])
            for face in faces:
                recognizer.embed(image, face["landmarks"])
        except Exception:
            errors += 1
        durations.append(time.monotonic() - start)
    average = sum(durations) / len(durations) if durations else None
    return {"total": len(items), "sample": len(durations), "sample_errors": errors,
            "seconds_per_photo": average,
            "estimated_hours": average * len(items) / 3600 if average is not None else None}


def runtime_report(session):
    import platform
    import sys
    import torch
    from importlib.metadata import version, PackageNotFoundError
    from .pipeline import now
    packages = {}
    for name in ("torch", "torchvision", "numpy", "Pillow", "opencv-python-headless",
                 "onnxruntime", "transformers", "huggingface-hub", "google-api-python-client"):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    report = {"recorded": now(), "python": sys.version, "platform": platform.platform(),
              "cuda": torch.version.cuda, "gpu": (torch.cuda.get_device_name(0)
              if torch.cuda.is_available() else None), "packages": packages}
    session.save("runtime", [report])
    return report


def reference_preview(drive, folder_url, detector):
    from .images import decode
    from PIL import ImageDraw
    from IPython.display import display
    folder = drive.folder(folder_url)
    for item in sorted(drive.photos(folder["id"], recursive=False), key=lambda x: x["id"]):
        image = decode(drive.read(item["id"]))
        faces = sorted(detector.detect(image), key=lambda f: (f["box"][0], f["box"][1]))
        draw = ImageDraw.Draw(image)
        for index, face in enumerate(faces):
            draw.rectangle(face["box"], outline="lime", width=max(2, image.width // 400))
            draw.text((face["box"][0], face["box"][1]), str(index), fill="yellow")
        image.thumbnail((600, 450))
        print(item["name"], "ID:", item["id"], "wajah:", len(faces))
        display(image)
