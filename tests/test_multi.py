import copy
import unittest
from unittest.mock import patch

from pencarian_foto.multi import (group_label, cluster, reference_groups, assign_faces,
                                  combination, folder_name, scan_multi, export_multi)
from pencarian_foto.session import Session


class FakeDrive:
    def __init__(self):
        self.files = {}
        self.sources = [
            {"id": "a", "name": "sama.jpg", "version": "1", "md5Checksum": "aaa"},
            {"id": "b", "name": "sama.jpg", "version": "1", "md5Checksum": "bbb"},
        ]
        self.copies = 0

    def create_folder(self, parent, name):
        ident = "folder" + str(len(self.files))
        item = {"id": ident, "name": name, "parent": parent,
                "mimeType": "application/vnd.google-apps.folder"}
        self.files[ident] = item
        return item

    def write_json(self, parent, name, data):
        ident = "json" + str(len(self.files))
        self.files[ident] = {"id": ident, "name": name, "parent": parent, "data": copy.deepcopy(data)}
        return self.files[ident]

    def children(self, parent):
        return [x for x in self.files.values() if x["parent"] == parent]

    def read_json(self, ident):
        return copy.deepcopy(self.files[ident]["data"])

    def photos(self, root, recursive=True, exclude=()):
        return self.sources

    def read(self, ident):
        return ident

    def get(self, ident):
        return next(x for x in self.sources if x["id"] == ident)

    def copy_photo_exact(self, source, parent):
        self.copies += 1
        ident = "copy" + str(self.copies)
        item = dict(source, id=ident, parent=parent, mimeType="image/jpeg")
        self.files[ident] = item
        return item


class Detector:
    def detect(self, image, tile_size=0):
        return [{"box": [0, 0, 2, 2], "landmarks": [image]}]


class Recognizer:
    def embed(self, image, landmarks):
        return [1, 0] if image == "a" else [0, 1]


class MultiTests(unittest.TestCase):
    def test_cluster_and_identity_sets(self):
        candidates = [{"number": 1, "file_id": "x", "vector": [1, 0]},
                      {"number": 2, "file_id": "x", "vector": [0, 1]},
                      {"number": 3, "file_id": "y", "vector": [1, 0]}]
        self.assertEqual(cluster(candidates), ["A", "B"])
        self.assertEqual(candidates[0]["suggested"], candidates[2]["suggested"])
        for c in candidates:
            c.update(revision=["1"], box=[0, 0, 2, 2])
        groups, manifest = reference_groups(candidates, {"1": "A", "2": "B", "3": "A"})
        self.assertEqual(len(groups["A"]), 2)
        self.assertEqual(len(manifest), 3)
        matches = assign_faces([[1, 0], [1, 0], [0, 1]], groups)
        self.assertEqual(combination(m["label"] for m in matches), ("A", "B"))
        self.assertEqual(folder_name(["B", "A", "A"]), "Wajah A + B")
        self.assertEqual(group_label(26), "AA")

    @patch("pencarian_foto.multi.decode", side_effect=lambda value: value)
    def test_scan_and_exact_name_export(self, _):
        drive = FakeDrive()
        session = Session.create(drive, "root", {"event_id": "event", "reference_id": "ref",
            "output_parent": "root", "recursive": True, "threshold": .5, "margin": .05,
            "labels": ["A", "B"]})
        rows = scan_multi(drive, session, Detector(), Recognizer(), {"A": [[1, 0]], "B": [[0, 1]]})
        self.assertEqual(rows["a"]["labels"], ["A"])
        self.assertEqual(rows["b"]["labels"], ["B"])
        selection = {"a": ["A", "B"], "b": ["A", "B"]}
        _, first = export_multi(drive, session, rows, selection)
        _, second = export_multi(drive, session, rows, selection)
        self.assertEqual([r["status"] for r in first], ["copied", "copied"])
        self.assertEqual([r["status"] for r in second], ["existing", "existing"])
        self.assertEqual(drive.copies, 2)
        self.assertEqual(drive.files[first[0]["target"]]["name"], "sama.jpg")
        self.assertEqual(drive.files[first[1]["target"]]["name"], "sama.jpg")
        self.assertNotEqual(first[0]["target"], first[1]["target"])


if __name__ == "__main__":
    unittest.main()
