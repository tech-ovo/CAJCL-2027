"""The only code that talks to the Drive puppet (apps-script/Code.gs).

Contest entries are filed under the AUTOMATED Drive root: one folder per
contest, then one per chapter. Chapters' scanned forms live under a separate
root (`drive.forms_root`, lib/formsfolder.py): the site makes each chapter's
folder, shares it with its sponsors and counts what is in it, but never opens
the files.

TWO IMPLEMENTATIONS, CHOSEN BY THE ENVIRONMENT
    APPS_SCRIPT_URL + APPS_SCRIPT_KEY   the real puppet
    DRIVE_LOCAL_DIR                     a folder on this machine, for local
                                        work and the test suite

In production neither fallback applies: with CAJCL_ENV=production and no
puppet configured, uploads fail with a sentence rather than landing on a
container's disk that disappears at the next scale-down.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import pathlib
import time
import urllib.error
import urllib.request


class DriveUnavailable(Exception):
    """Drive could not be reached, or is not configured. Nothing was saved."""


class Drive:
    def mkdir(self, parent_id: str, name: str) -> str:
        raise NotImplementedError

    def upload(self, folder_id: str, name: str, mime_type: str, data: bytes) -> str:
        raise NotImplementedError

    def fetch(self, file_id: str) -> bytes:
        raise NotImplementedError

    def trash(self, file_id: str) -> None:
        raise NotImplementedError

    def list(self, folder_id: str) -> list[dict]:
        """The folder's contents: [{id, name, kind ('file'|'folder'), size,
        updated (ISO)}]."""
        raise NotImplementedError

    def convert(self, folder_id: str, name: str, doc_id: str) -> tuple[str, str]:
        """Turn a Google Doc into a cleaned HTML file called `name` in a folder
        that anyone with the link can read. The SAME file is rewritten on every
        call, so its link never changes. Returns (file id, public download URL).
        """
        raise NotImplementedError

    def share(self, folder_id: str, email: str) -> str | None:
        """Make `email` an editor of the folder, with no notification email and
        no re-sharing. Returns None, or Google's reason it could not."""
        raise NotImplementedError

    def unshare(self, folder_id: str, email: str) -> None:
        raise NotImplementedError

    def count(self, folder_id: str) -> list[dict]:
        """Each subfolder with how many files it holds: [{id, name, files}]."""
        raise NotImplementedError


class AppsScriptDrive(Drive):
    """Signed requests to the puppet's /exec URL.

    Apps Script answers a POST with a 302 to googleusercontent.com, which must
    be followed with a GET. urllib does exactly that for a 302, which is why
    this uses urllib rather than anything cleverer.
    """

    TIMEOUT_SECONDS = 90
    CONVERT_TIMEOUT_SECONDS = 55
    # Folder housekeeping answers in seconds. Kept well under the 60 s a web
    # request is allowed, so a slow Google is an error message, not a request
    # Modal kills with no CORS headers ("could not reach the server").
    QUICK_TIMEOUT_SECONDS = 25
    COUNT_TIMEOUT_SECONDS = 50

    def __init__(self, url: str, key: str):
        self.url = url
        self.key = key.encode()

    def _call(self, op: str, _timeout: int | None = None, **fields) -> dict:
        ts = str(int(time.time()))
        # Must match verify() in Code.gs, field for field.
        material = ".".join([ts, op, fields.get("folderId", ""),
                             fields.get("name", ""), fields.get("fileId", "")])
        sig = hmac.new(self.key, material.encode(), hashlib.sha256).hexdigest()
        body = json.dumps({"op": op, "ts": ts, "sig": sig, **fields}).encode()
        request = urllib.request.Request(
            self.url, data=body, method="POST",
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request,
                                        timeout=_timeout or self.TIMEOUT_SECONDS) as response:
                payload = json.loads(response.read().decode())
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            raise DriveUnavailable(f"Drive did not answer ({error}).") from None
        if not payload.get("ok"):
            raise DriveUnavailable(f"Drive refused the request: {payload.get('error')}")
        return payload

    def mkdir(self, parent_id: str, name: str) -> str:
        return self._call("mkdir", _timeout=self.QUICK_TIMEOUT_SECONDS,
                          folderId=parent_id, name=name)["folderId"]

    def upload(self, folder_id: str, name: str, mime_type: str, data: bytes) -> str:
        return self._call("upload", folderId=folder_id, name=name, mimeType=mime_type,
                          contentBase64=base64.b64encode(data).decode())["fileId"]

    def fetch(self, file_id: str) -> bytes:
        return base64.b64decode(self._call("fetch", fileId=file_id)["contentBase64"])

    def trash(self, file_id: str) -> None:
        self._call("trash", _timeout=self.QUICK_TIMEOUT_SECONDS, fileId=file_id)

    def list(self, folder_id: str) -> list[dict]:
        return list(self._call("list", _timeout=self.QUICK_TIMEOUT_SECONDS,
                               folderId=folder_id).get("entries") or [])

    def share(self, folder_id: str, email: str) -> str | None:
        # The address travels in the signed `name` field.
        answer = self._call("share", _timeout=self.QUICK_TIMEOUT_SECONDS,
                            folderId=folder_id, name=email)
        return None if answer.get("shared") else (answer.get("error") or "Drive refused.")

    def unshare(self, folder_id: str, email: str) -> None:
        self._call("unshare", _timeout=self.QUICK_TIMEOUT_SECONDS,
                   folderId=folder_id, name=email)

    def count(self, folder_id: str) -> list[dict]:
        return list(self._call("count", _timeout=self.COUNT_TIMEOUT_SECONDS,
                               folderId=folder_id).get("folders") or [])

    def convert(self, folder_id: str, name: str, doc_id: str) -> tuple[str, str]:
        # The Doc's id travels in `fileId`, which is signed (see verify() in
        # Code.gs): a captured request cannot be pointed at another Doc.
        #
        # Under the 60 s the web function is allowed per request: a Doc with a
        # lot of pictures that takes longer is reported, not left hanging.
        payload = self._call("convert", _timeout=self.CONVERT_TIMEOUT_SECONDS,
                             folderId=folder_id, name=name, fileId=doc_id)
        return payload["fileId"], payload["url"]


class LocalDrive(Drive):
    """Folders on disk, with paths as ids. For development and tests only.

    Ids are paths relative to the root, and every one is resolved and checked
    to stay inside it, so a crafted id cannot read a file elsewhere.
    """

    def __init__(self, root: str):
        self.root = pathlib.Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, ident: str) -> pathlib.Path:
        path = (self.root / ident).resolve()
        if path != self.root and self.root not in path.parents:
            raise DriveUnavailable("that is not a file in the local Drive")
        return path

    @staticmethod
    def _safe(name: str) -> str:
        return "".join(c if c.isalnum() or c in " .,-_()" else "_" for c in name).strip() or "_"

    def mkdir(self, parent_id: str, name: str) -> str:
        path = self._path(parent_id) / self._safe(name)
        path.mkdir(parents=True, exist_ok=True)
        return str(path.relative_to(self.root))

    def upload(self, folder_id: str, name: str, mime_type: str, data: bytes) -> str:
        folder = self._path(folder_id)
        folder.mkdir(parents=True, exist_ok=True)
        stem = self._safe(name)
        path = folder / stem
        counter = 1
        while path.exists():        # Drive keeps both; so does this
            counter += 1
            path = folder / f"{counter} {stem}"
        path.write_bytes(data)
        return str(path.relative_to(self.root))

    def fetch(self, file_id: str) -> bytes:
        path = self._path(file_id)
        if not path.is_file():
            raise DriveUnavailable("that file is no longer in the local Drive")
        return path.read_bytes()

    def trash(self, file_id: str) -> None:
        path = self._path(file_id)
        if path.exists() and path != self.root:
            trash = self.root / ".trash"
            trash.mkdir(exist_ok=True)
            path.replace(trash / f"{int(time.time() * 1000)} {path.name}")

    # Sharing is recorded in a file beside the folders. An address at
    # `nogoogle.test` is refused, the way Drive refuses an address with no
    # Google account behind it.
    def _shares(self) -> dict:
        path = self.root / ".shares.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def _save_shares(self, shares: dict) -> None:
        (self.root / ".shares.json").write_text(json.dumps(shares), encoding="utf-8")

    def share(self, folder_id: str, email: str) -> str | None:
        if email.lower().endswith("@nogoogle.test"):
            return "There is no Google account for this address."
        shares = self._shares()
        people = set(shares.get(folder_id, []))
        people.add(email.lower())
        shares[folder_id] = sorted(people)
        self._save_shares(shares)
        return None

    def unshare(self, folder_id: str, email: str) -> None:
        shares = self._shares()
        shares[folder_id] = [e for e in shares.get(folder_id, []) if e != email.lower()]
        self._save_shares(shares)

    def shared_with(self, folder_id: str) -> list[str]:
        return self._shares().get(folder_id, [])

    def count(self, folder_id: str) -> list[dict]:
        out = []
        for entry in self.list(folder_id):
            if entry["kind"] != "folder":
                continue
            files = sum(1 for p in self._path(entry["id"]).rglob("*") if p.is_file())
            out.append({"id": entry["id"], "name": entry["name"], "files": files})
        return out

    def list(self, folder_id: str) -> list[dict]:
        folder = self._path(folder_id)
        if not folder.is_dir():
            return []
        out = []
        for path in sorted(folder.iterdir()):
            if path.name in (".trash", ".shares.json"):
                continue
            out.append({"id": str(path.relative_to(self.root)), "name": path.name,
                        "kind": "folder" if path.is_dir() else "file",
                        "size": path.stat().st_size if path.is_file() else None,
                        "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                 time.gmtime(path.stat().st_mtime))})
        return out

    def convert(self, folder_id: str, name: str, doc_id: str) -> tuple[str, str]:
        """The "Doc" is a file already holding the exported HTML."""
        from . import htmlclean
        source = self.fetch(doc_id)
        try:
            body = htmlclean.clean(source.decode("utf-8", "replace"))
        except ValueError as error:
            raise DriveUnavailable(str(error)) from None
        folder = self._path(folder_id)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / self._safe(name)
        path.write_text(body, encoding="utf-8")
        file_id = str(path.relative_to(self.root))
        return file_id, f"local:{file_id}"


_override: Drive | None = None


def use(drive: Drive | None) -> None:
    """Install a Drive for the test suite, or None to go back to the environment."""
    global _override
    _override = drive


def client(what: str = "Contest uploads") -> Drive:
    if _override is not None:
        return _override
    url = os.environ.get("APPS_SCRIPT_URL")
    key = os.environ.get("APPS_SCRIPT_KEY")
    if url and key:
        return AppsScriptDrive(url, key)
    local = os.environ.get("DRIVE_LOCAL_DIR")
    if local and os.environ.get("CAJCL_ENV") != "production":
        return LocalDrive(local)
    raise DriveUnavailable(
        f"{what} are not switched on yet: the Drive connection is not "
        "configured. Nothing was saved. Please tell state@uhsjcl.org.")


def root_folder(configured: str, what: str = "Contest uploads") -> str:
    """The contests root. A local Drive needs no folder id and uses its own root."""
    if configured:
        return configured
    if isinstance(client(), LocalDrive):
        return "."
    raise DriveUnavailable(
        f"{what} are not switched on yet: no Drive folder is set for "
        "them in Settings. Nothing was saved. Please tell state@uhsjcl.org.")
