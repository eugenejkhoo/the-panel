"""A tiny stand-in for the Anthropic client's Managed Agents surface, for controller tests."""
from __future__ import annotations

import threading
from types import SimpleNamespace


class FakeStream:
    """Yields events; optionally raises after them, or calls ``on_end`` when exhausted."""

    def __init__(self, events=(), *, raise_after: Exception | None = None, on_end=None):
        self.events = list(events)
        self.raise_after = raise_after
        self.on_end = on_end
        self.closed = False

    def __iter__(self):
        yield from self.events
        if self.raise_after:
            raise self.raise_after
        if self.on_end:
            self.on_end()

    def close(self):
        self.closed = True


class FakeClient:
    def __init__(self):
        self.calls: list[tuple] = []          # ordered log of everything the controller did
        self.sent: list[dict] = []            # every event sent to the session
        self.primary_streams: list[FakeStream] = []
        self.history: list[dict] = []         # what events.list returns
        self.file_listings: list[list] = []   # successive results of beta.files.list
        self.downloads: dict[str, bytes] = {}
        self.updated: list[dict] = []
        self.created: dict | None = None
        self.uploaded: list = []
        self.sent_event = threading.Event()

        client = self

        class Events:
            def stream(self, session_id):
                client.calls.append(("stream", session_id))
                return client.primary_streams.pop(0) if client.primary_streams else FakeStream()

            def list(self, session_id, limit=1000):
                client.calls.append(("list", session_id))
                return list(client.history)

            def send(self, session_id, events):
                client.calls.append(("send", [e["type"] for e in events]))
                client.sent.extend(events)
                client.sent_event.set()

        class ThreadEvents:
            def stream(self, thread_id, session_id):
                return FakeStream()

            def list(self, thread_id, session_id, limit=1000):
                return []

        class Sessions:
            events = Events()
            threads = SimpleNamespace(events=ThreadEvents())

            def create(self, **kwargs):
                client.created = kwargs
                client.calls.append(("create",))
                return SimpleNamespace(id="sesn_test")

            def update(self, session_id, **kwargs):
                client.updated.append(kwargs)

        class BetaFiles:
            def list(self, scope_id, betas):
                client.calls.append(("files.list", scope_id, tuple(betas)))
                return client.file_listings.pop(0) if client.file_listings else []

            def download(self, file_id):
                data = client.downloads.get(file_id, b"")
                return SimpleNamespace(write_to_file=lambda path: path.write_bytes(data))

        class Files:
            def upload(self, file):
                client.uploaded.append(file)
                return SimpleNamespace(id="file_uploaded")

        self.beta = SimpleNamespace(sessions=Sessions(), files=BetaFiles())
        self.files = Files()


def remote_file(fid: str, filename: str, created_at: str = "2026-12-01T00:00:00Z"):
    return SimpleNamespace(id=fid, filename=filename, created_at=created_at)
