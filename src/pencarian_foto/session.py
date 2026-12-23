"""Checkpoint berupa bagian JSON yang ditulis sekali ke folder sesi."""

from datetime import datetime, timezone
from uuid import uuid4
import hashlib
import json
import warnings


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


def revision(item):
    return (str(item.get("version", "")), item.get("modifiedTime", ""),
            item.get("md5Checksum", ""), str(item.get("size", "")))


class Session:
    def __init__(self, drive, folder_id, manifest):
        self.drive, self.folder_id, self.manifest = drive, folder_id, manifest

    @classmethod
    def create(cls, drive, parent, config):
        ident = str(uuid4())
        folder = drive.create_folder(parent, "pencarian-sesi-" + ident)
        manifest = {"schema": 1, "id": ident, "config": config,
                    "created": datetime.now(timezone.utc).isoformat()}
        drive.write_json(folder["id"], "manifest.json", manifest)
        return cls(drive, folder["id"], manifest)

    @classmethod
    def resume(cls, drive, folder_id):
        manifests = [x for x in drive.children(folder_id) if x["name"] == "manifest.json"]
        if len(manifests) != 1:
            raise ValueError("Folder sesi harus memiliki tepat satu manifest.json.")
        manifest = drive.read_json(manifests[0]["id"])
        if manifest.get("schema") != 1:
            raise ValueError("Versi sesi tidak didukung.")
        return cls(drive, folder_id, manifest)

    def save(self, kind, records):
        if not records:
            return
        payload = {"schema": 1, "kind": kind, "records": records}
        payload["checksum"] = fingerprint(payload)
        self.drive.write_json(self.folder_id, f"{kind}-{uuid4()}.json", payload)

    def records(self, kind):
        result = []
        for item in sorted(self.drive.children(self.folder_id),
                           key=lambda x: (x.get("modifiedTime", ""), x["id"])):
            if not item["name"].startswith(kind + "-") or not item["name"].endswith(".json"):
                continue
            try:
                part = self.drive.read_json(item["id"])
                checksum = part.pop("checksum", None)
                if part.get("schema") != 1 or part.get("kind") != kind or fingerprint(part) != checksum:
                    raise ValueError("Checksum tidak sesuai.")
            except (ValueError, TypeError, AttributeError) as exc:
                warnings.warn("Bagian sesi tidak lengkap dilewati: " + item["name"] + " · " + str(exc))
                continue
            result.extend(part["records"])
        return result
