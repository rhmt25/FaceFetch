import copy
import unittest
from unittest.mock import patch

from pencarian_foto.links import drive_id
from pencarian_foto.matching import normalize, similarity, best_match, categorize
from pencarian_foto.session import Session, fingerprint, revision
from pencarian_foto.pipeline import scan, classified, export, outside_source
from pencarian_foto.evaluation import wilson, labels_from_csv, metrics, calibrate, evaluate_session


class MemoryDrive:
    def __init__(self):
        self.files = {}
        self.items = [{"id": "a", "name": "a.jpg", "version": "1"},
                      {"id": "b", "name": "b.jpg", "version": "1"}]
        self.copies = {}

    def create_folder(self, parent, name):
        ident = "folder" + str(len(self.files))
        item = {"id": ident, "name": name, "parent": parent,
                "mimeType": "application/vnd.google-apps.folder"}
        self.files[ident] = item
        return item

    def write_json(self, parent, name, data):
        ident = "file" + str(len(self.files))
        self.files[ident] = {"id": ident, "name": name, "parent": parent, "data": copy.deepcopy(data)}
        return self.files[ident]

    def children(self, parent):
        return [x for x in self.files.values() if x.get("parent") == parent]

    def read_json(self, ident):
        return copy.deepcopy(self.files[ident]["data"])

    def photos(self, root, recursive, exclude=()):
        return iter(self.items)

    def read(self, ident):
        return ident

    def get(self, ident):
        return next((x for x in self.items if x["id"] == ident), self.files.get(ident))

    def copy_photo(self, source, parent, session_id):
        key = (source["id"], parent, session_id)
        if key in self.copies:
            return self.copies[key], False
        self.copies[key] = {"id": "copy-" + source["id"]}
        return self.copies[key], True


class Detector:
    def detect(self, image, tile_size=0):
        return [] if image == "b" else [{"box": [0, 0, 10, 10], "landmarks": []}]


class Recognizer:
    def embed(self, image, landmarks):
        return [1, 0]


class CoreTests(unittest.TestCase):
    def test_links(self):
        for value in ("abc_123", "https://drive.google.com/drive/u/0/folders/abc_123?usp=sharing",
                      "https://drive.google.com/open?id=abc_123"):
            self.assertEqual(drive_id(value), "abc_123")
        for value in ("", "https://example.com/drive/folders/abc", "https://drive.google.com/"):
            with self.assertRaises(ValueError):
                drive_id(value)

    def test_matching(self):
        self.assertEqual(normalize([3, 0]), [1, 0])
        self.assertEqual(similarity([1, 0], [0, 1]), 0)
        self.assertEqual(best_match([[0, 1], [1, 0]], [[1, 0]]), (1, 1))
        self.assertEqual(categorize(None, .7, .3), "no_face")
        self.assertEqual(categorize(.5, .7, .3), "review")
        with self.assertRaises(ValueError):
            normalize([0, 0])
        with self.assertRaises(ValueError):
            categorize(.5, .2, .7)

    def test_session_resume_and_corruption(self):
        drive = MemoryDrive()
        session = Session.create(drive, "root", {"x": 1})
        session.save("scan", [{"id": "a"}])
        resumed = Session.resume(drive, session.folder_id)
        self.assertEqual(resumed.records("scan"), [{"id": "a"}])
        part = next(x for x in drive.children(session.folder_id) if x["name"].startswith("scan-"))
        part["data"]["records"][0]["id"] = "changed"
        with self.assertWarns(UserWarning):
            self.assertEqual(resumed.records("scan"), [])

    @patch("pencarian_foto.pipeline.decode", side_effect=lambda value: value)
    def test_scan_resume_export(self, _decode):
        drive = MemoryDrive()
        config = {"event_id": "event", "reference_id": "refs", "recursive": True, "tile_size": 0, "high": .7,
                  "low": .3, "output_parent": "root", "validated": False}
        session = Session.create(drive, "root", config)
        rows = scan(drive, session, Detector(), Recognizer(), [[1, 0]], checkpoint_size=1)
        self.assertEqual(rows["a"]["status"], "review")
        self.assertEqual(rows["b"]["status"], "no_face")
        self.assertEqual(len(session.records("scan")), 2)
        scan(drive, session, Detector(), Recognizer(), [[1, 0]])
        self.assertEqual(len(session.records("scan")), 2)
        drive.items[0]["version"] = "2"
        rows = scan(drive, session, Detector(), Recognizer(), [[1, 0]])
        self.assertEqual(len(session.records("scan")), 3)
        _, first = export(drive, session, ["a"], rows)
        _, second = export(drive, session, ["a"], rows)
        self.assertEqual(first[0]["status"], "copied")
        self.assertEqual(second[0]["status"], "existing")
        self.assertEqual(classified(session, rows)["a"]["status"], "review")
        drive.items[0]["version"] = "3"
        _, third = export(drive, session, ["a"], rows)
        self.assertEqual(third[0]["status"], "failed")

    def test_evaluation(self):
        labels = labels_from_csv(b"id,label,split\na,1,calibration\nb,0,calibration\nc,1,evaluation\n")
        records = {"a": {"score": .8}, "b": {"score": .1}, "c": {"score": .9}}
        self.assertEqual(calibrate(records, labels), .8)
        self.assertEqual(metrics(records, labels, .8, "evaluation")["recall"], 1)
        self.assertLess(wilson(1, 1)[0], .99)
        drive = MemoryDrive()
        session = Session.create(drive, "root", {})
        report = evaluate_session(session, records,
            b"id,label,split\na,1,calibration\nb,0,calibration\nc,1,evaluation\n")
        self.assertFalse(report["validated"])
        self.assertEqual(len(session.records("evaluation")), 1)


if __name__ == "__main__":
    unittest.main()
