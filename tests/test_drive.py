import unittest
from pencarian_foto.drive import Drive, FOLDER, SHORTCUT


class Request:
    method = "GET"

    def __init__(self, value):
        self.value = value
        self.headers = {}

    def execute(self, num_retries):
        return self.value


class Files:
    def __init__(self):
        self.requests = []

    def get(self, fileId, **kwargs):
        value = {"id": fileId, "name": fileId, "mimeType": FOLDER,
                 "capabilities": {"canAddChildren": True}}
        request = Request(value)
        self.requests.append(request)
        return request

    def list(self, q, pageToken=None, **kwargs):
        if "'root'" in q:
            if pageToken is None:
                return Request({"files": [{"id": "a", "mimeType": "image/jpeg"}],
                                "nextPageToken": "next"})
            return Request({"files": [
                {"id": "shortcut", "name": "link", "mimeType": SHORTCUT,
                 "shortcutDetails": {"targetId": "child", "targetResourceKey": "key"}},
                {"id": "a", "mimeType": "image/jpeg"}]})
        if "'child'" in q:
            return Request({"files": [{"id": "b", "mimeType": "image/png"}]})
        return Request({"files": []})


class Service:
    def __init__(self):
        self.resource = Files()

    def files(self):
        return self.resource


class DriveTests(unittest.TestCase):
    def test_link_keys_and_pagination(self):
        service = Service()
        drive = Drive(service)
        folder = drive.folder("https://drive.google.com/drive/folders/root?resourcekey=abc", writable=True)
        self.assertEqual(folder["id"], "root")
        self.assertIn("root/abc", service.resource.requests[0].headers["X-Goog-Drive-Resource-Keys"])
        self.assertEqual([x["id"] for x in drive.photos("root")], ["a", "b"])
        self.assertEqual(drive.resource_keys["child"], "key")
        self.assertEqual([x["id"] for x in drive.photos("root", exclude=["child"])], ["a"])


if __name__ == "__main__":
    unittest.main()
