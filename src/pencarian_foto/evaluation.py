"""Evaluasi tingkat foto dengan pembagian kalibrasi dan evaluasi."""

import csv
import io
import math


def wilson(success, total, z=1.96):
    if not total:
        return None
    p = success / total
    den = 1 + z * z / total
    center = (p + z * z / (2 * total)) / den
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / den
    return [max(0, center - margin), min(1, center + margin)]


def labels_from_csv(data):
    rows = {}
    for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))):
        ident, label, split = row["id"].strip(), row["label"].strip(), row["split"].strip()
        if ident in rows or not ident or label not in ("0", "1") or split not in ("calibration", "evaluation"):
            raise ValueError("CSV perlu id unik, label 0/1, dan split calibration/evaluation.")
        rows[ident] = (int(label), split)
    return rows


def metrics(records, labels, threshold, split):
    tp = fp = fn = tn = missing = 0
    for ident, (label, group) in labels.items():
        if group != split:
            continue
        row = records.get(ident)
        if not row or row.get("status") == "failed":
            missing += 1
            predicted = False
        else:
            predicted = row.get("score") is not None and row["score"] >= threshold
        tp += int(label == 1 and predicted)
        fp += int(label == 0 and predicted)
        fn += int(label == 1 and not predicted)
        tn += int(label == 0 and not predicted)
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "missing_or_failed": missing,
            "precision": tp / (tp + fp) if tp + fp else None,
            "precision_ci95": wilson(tp, tp + fp),
            "recall": tp / (tp + fn) if tp + fn else None}


def calibrate(records, labels, target=.99):
    scores = sorted({r["score"] for ident, r in records.items()
                     if ident in labels and labels[ident][1] == "calibration"
                     and r.get("score") is not None})
    candidates = []
    for threshold in scores:
        result = metrics(records, labels, threshold, "calibration")
        if result["precision"] is not None and result["precision"] >= target:
            candidates.append((result["recall"] or 0, threshold))
    return max(candidates)[1] if candidates else None


def evaluate_session(session, records, csv_data, low=.35, target=.99):
    from .pipeline import now
    labels = labels_from_csv(csv_data)
    high = calibrate(records, labels, target)
    report = {"recorded": now(), "target": target, "high": high, "low": low}
    if high is not None:
        report["calibration"] = metrics(records, labels, high, "calibration")
        report["evaluation"] = metrics(records, labels, high, "evaluation")
    interval = report.get("evaluation", {}).get("precision_ci95")
    valid = high is not None and -1 <= low <= high and interval is not None and interval[0] >= target
    report["validated"] = valid
    session.save("evaluation", [report])
    if valid:
        session.save("policy", [{"recorded": now(), "high": high, "low": low, "validated": True}])
    return report


def label_template(records):
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(["id", "name", "label", "split"])
    for ident, row in sorted(records.items(), key=lambda pair: pair[1]["name"]):
        writer.writerow([ident, row["name"], "", ""])
    return out.getvalue().encode("utf-8")


def compare_candidate(drive, session, detector, current_rows, csv_data, model, flip,
                      detection_size=None, tile_size=None):
    import time
    from .images import decode
    from .matching import best_match
    from .pipeline import reference_faces, now
    from .recognition import Recognizer

    labels = {i: x for i, x in labels_from_csv(csv_data).items() if x[1] == "calibration"}
    if not labels:
        raise ValueError("Perbandingan membutuhkan label calibration.")
    config = session.manifest["config"]
    revision = config["model_revision"] if model == config["model"] else None
    candidate = Recognizer(model, device="cpu", revision=revision, flip=flip)
    if detection_size is not None:
        from .detection import SCRFD
        detector = SCRFD(detector.path, size=detection_size)
    tile_size = config["tile_size"] if tile_size is None else tile_size
    refs, _ = reference_faces(drive, config["reference_id"], detector, candidate, config["choices"])
    records = {}
    started = time.monotonic()
    bytes_before = drive.bytes_read
    for ident in sorted(labels):
        if ident not in current_rows:
            continue
        try:
            image = decode(drive.read(ident))
            faces = detector.detect(image, tile_size)
            vectors = [candidate.embed(image, f["landmarks"]) for f in faces]
            score, _ = best_match(vectors, refs)
            records[ident] = {"score": score, "status": "review"}
        except Exception:
            records[ident] = {"score": None, "status": "failed"}
    result = {"recorded": now(), "model": model, "revision": candidate.revision,
              "flip": flip, "detection_size": detection_size or config["size"],
              "tile_size": tile_size, "seconds": time.monotonic() - started,
              "downloaded_bytes": drive.bytes_read - bytes_before}
    for name, data in (("current", current_rows), ("candidate", records)):
        threshold = calibrate(data, labels)
        result[name] = {"threshold": threshold, "metrics": (
            metrics(data, labels, threshold, "calibration") if threshold is not None else None)}
    session.save("comparison", [result])
    return result


def evaluate_selection(session, records, selected, csv_data, low):
    from .pipeline import now
    labels = labels_from_csv(csv_data)
    manual = {i: {"status": "review", "score": 1 if i in selected else 0} for i in records}
    report = {"recorded": now(), "automatic_candidates": metrics(records, labels, low, "evaluation"),
              "after_review": metrics(manual, labels, .5, "evaluation")}
    session.save("review_evaluation", [report])
    return report
