"""Sending email: sign-in codes, a sponsor's registration confirmation, and
the alert to the chairs when a sponsor changes their address on first sign-in.
Nothing else is sent automatically.

Mail goes through the Apps Script puppet's `send` op (apps-script/Code.gs),
which calls GmailApp as the deploying account with `from` set to the
`state@uhsjcl.org` alias. That alias must be a verified "Send mail as"
address on the account that deploys the script.

TWO IMPLEMENTATIONS, CHOSEN BY THE ENVIRONMENT
    MAIL_SCRIPT_URL + MAIL_SCRIPT_KEY   a separate mail-only deployment, when
                                        the alias lives on a different Google
                                        account from the Drive puppet
    APPS_SCRIPT_URL + APPS_SCRIPT_KEY   otherwise, the Drive puppet itself
    (neither, not production)           LocalMail: kept in memory and printed,
                                        so a developer can read the code from
                                        the server log; MAIL_LOCAL_DIR also
                                        writes each message to a JSON file
In production with neither, sending raises MailUnavailable.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

FROM_ADDRESS = "state@uhsjcl.org"
FROM_NAME = "CAJCL State Convention"


class MailUnavailable(Exception):
    """The email could not be sent. Nothing was delivered."""


class Mailer:
    def send(self, to: str, subject: str, text: str, html: str | None = None) -> None:
        raise NotImplementedError


def body_digest(subject: str, text: str, html: str | None) -> str:
    """Signed in place of the body, which is too long to sign field by field.
    Code.gs computes the same digest; change both or neither."""
    material = subject + "\n" + text + "\n" + (html or "")
    return hashlib.sha256(material.encode()).hexdigest()


class AppsScriptMail(Mailer):
    TIMEOUT_SECONDS = 30

    def __init__(self, url: str, key: str):
        self.url = url
        self.key = key.encode()

    def send(self, to: str, subject: str, text: str, html: str | None = None) -> None:
        ts = str(int(time.time()))
        digest = body_digest(subject, text, html)
        # The same signed string as every other puppet op (drive.py):
        # ts.op.folderId.name.fileId, with the recipient as `name` and the
        # body's digest as `fileId`, so a captured request cannot be re-aimed
        # at another address or carry a different message.
        material = ".".join([ts, "send", "", to, digest])
        sig = hmac.new(self.key, material.encode(), hashlib.sha256).hexdigest()
        body = json.dumps({
            "op": "send", "ts": ts, "sig": sig, "name": to, "fileId": digest,
            "subject": subject, "text": text, "html": html or "",
            "from": FROM_ADDRESS, "fromName": FROM_NAME,
        }).encode()
        request = urllib.request.Request(
            self.url, data=body, method="POST",
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.TIMEOUT_SECONDS) as response:
                payload = json.loads(response.read().decode())
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            raise MailUnavailable(f"The mail service did not answer ({error}).") from None
        if not payload.get("ok"):
            raise MailUnavailable(f"The mail service refused: {payload.get('error')}")


class LocalMail(Mailer):
    """For development and tests. `sent` holds every message, newest last."""

    def __init__(self, folder: str | None = None, *, echo: bool = True):
        self.sent: list[dict] = []
        self.folder = pathlib.Path(folder) if folder else None
        self.echo = echo

    def send(self, to: str, subject: str, text: str, html: str | None = None) -> None:
        message = {"to": to, "subject": subject, "text": text, "html": html,
                   "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        self.sent.append(message)
        if self.folder:
            self.folder.mkdir(parents=True, exist_ok=True)
            name = f"{time.time_ns()}.json"
            (self.folder / name).write_text(json.dumps(message, indent=2), encoding="utf-8")
        if self.echo:
            print(f"[mail] to {to}: {subject}\n{text}\n", file=sys.stderr)


_override: Mailer | None = None
_local: LocalMail | None = None


def use(mailer: Mailer | None) -> None:
    """Install a Mailer for the test suite, or None to go back to the environment."""
    global _override
    _override = mailer


def client() -> Mailer:
    global _local
    if _override is not None:
        return _override
    for url_var, key_var in (("MAIL_SCRIPT_URL", "MAIL_SCRIPT_KEY"),
                             ("APPS_SCRIPT_URL", "APPS_SCRIPT_KEY")):
        url, key = os.environ.get(url_var), os.environ.get(key_var)
        if url and key:
            return AppsScriptMail(url, key)
    if os.environ.get("CAJCL_ENV") == "production":
        raise MailUnavailable("Email is not configured on the server.")
    if _local is None:
        _local = LocalMail(os.environ.get("MAIL_LOCAL_DIR"))
    return _local
