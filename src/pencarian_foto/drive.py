"""Operasi Drive untuk berkas foto dan catatan sesi."""

import io
import json
from urllib.parse import parse_qs, urlparse
from .links import drive_id

FOLDER = "application/vnd.google-apps.folder"
SHORTCUT = "application/vnd.google-apps.shortcut"
FIELDS = ("id,name,mimeType,modifiedTime,version,size,md5Checksum,parents,"
          "capabilities(canDownload,canAddChildren,canCopy),shortcutDetails,appProperties,trashed")


def _quote(value):
    return str(value).replace("\\", "\\\\").replace("'", "\\'")


class Drive:
    def __init__(self, service):
        self.service = service
        self.resource_keys = {}
        self.bytes_read = 0

    def execute(self, request):
        if self.resource_keys:
            request.headers["X-Goog-Drive-Resource-Keys"] = ",".join(
                f"{ident}/{key}" for ident, key in self.resource_keys.items())
        return request.execute(num_retries=0 if request.method == "POST" else 5)

    def get(self, file_id):
        return self.execute(self.service.files().get(
            fileId=file_id, fields=FIELDS, supportsAllDrives=True))

    def register_link(self, value):
        ident = drive_id(value)
        key = parse_qs(urlparse(value).query).get("resourcekey", [None])[0]
        if key:
            self.resource_keys[ident] = key
        return ident

    def folder(self, value, writable=False):
        ident = self.register_link(value)
        item = self.get(ident)
        if item["mimeType"] != FOLDER or item.get("trashed"):
            raise ValueError("Tautan harus menunjuk folder yang aktif.")
        if writable and not item.get("capabilities", {}).get("canAddChildren", False):
            raise ValueError("Folder tujuan tidak dapat ditulisi.")
        return item

    def children(self, folder_id, extra=""):
        query = f"'{_quote(folder_id)}' in parents and trashed = false"
        if extra:
            query += " and " + extra
        token = None
        while True:
            page = self.execute(self.service.files().list(
                q=query, fields=f"nextPageToken,files({FIELDS})", pageToken=token,
                pageSize=1000, supportsAllDrives=True, includeItemsFromAllDrives=True))
            yield from page.get("files", [])
            token = page.get("nextPageToken")
            if not token:
                break

    def photos(self, root, recursive=True, exclude=()):
        pending, visited, found = [root], set(exclude), set()
        while pending:
            folder = pending.pop()
            if folder in visited:
                continue
            visited.add(folder)
            for item in self.children(folder):
                if item["mimeType"] == SHORTCUT:
                    details = item.get("shortcutDetails", {})
                    target = details.get("targetId")
                    if not target:
                        continue
                    if details.get("targetResourceKey"):
                        self.resource_keys[target] = details["targetResourceKey"]
                    try:
                        item = self.get(target)
                    except Exception as exc:
                        yield {"id": target, "name": item["name"], "listing_error": str(exc)}
                        continue
                if item["mimeType"] == FOLDER:
                    if recursive:
                        pending.append(item["id"])
                elif item["mimeType"].startswith("image/") and item["id"] not in found:
                    found.add(item["id"])
                    yield item

    def read(self, file_id):
        content = self.execute(self.service.files().get_media(
            fileId=file_id, supportsAllDrives=True))
        self.bytes_read += len(content)
        return content

    def create_folder(self, parent, name):
        return self.execute(self.service.files().create(
            body={"name": name, "mimeType": FOLDER, "parents": [parent]},
            fields=FIELDS, supportsAllDrives=True))

    def write_json(self, parent, name, data):
        return self.write_bytes(parent, name, json.dumps(
            data, ensure_ascii=False, allow_nan=False).encode("utf-8"), "application/json")

    def write_bytes(self, parent, name, content, mime):
        from googleapiclient.http import MediaIoBaseUpload
        media = MediaIoBaseUpload(io.BytesIO(content), mimetype=mime, resumable=False)
        return self.execute(self.service.files().create(
            body={"name": name, "parents": [parent]}, media_body=media,
            fields=FIELDS, supportsAllDrives=True))

    def read_json(self, file_id):
        return json.loads(self.read(file_id))

    def copy_photo(self, source, parent, session_id):
        # Properti salinan memungkinkan pemulihan setelah respons terputus.
        tag = f"appProperties has {{ key='sourceId' and value='{_quote(source['id'])}' }}"
        tag += f" and appProperties has {{ key='sessionId' and value='{_quote(session_id)}' }}"
        existing = list(self.children(parent, tag))
        if existing:
            return existing[0], False
        result = self.execute(self.service.files().copy(
            fileId=source["id"], supportsAllDrives=True, fields=FIELDS,
            body={"name": source["name"], "parents": [parent],
                  "appProperties": {"sourceId": source["id"], "sessionId": session_id}}))
        return result, True

    def copy_photo_exact(self, source, parent):
        return self.execute(self.service.files().copy(
            fileId=source["id"], supportsAllDrives=True, fields=FIELDS,
            body={"name": source["name"], "parents": [parent]}))


def colab_drive():
    from google.colab import auth
    import google.auth
    from googleapiclient.discovery import build
    auth.authenticate_user()
    credentials, _ = google.auth.default()
    return Drive(build("drive", "v3", credentials=credentials, cache_discovery=False))
