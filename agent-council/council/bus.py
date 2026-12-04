"""A small thread-safe event bus with history, so late-joining browsers can catch up."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Callable

Subscriber = Callable[[dict], None]


class EventBus:
    def __init__(self, recorder_path: Path | None = None) -> None:
        self._lock = threading.Lock()
        self._history: list[dict] = []
        self._subscribers: list[Subscriber] = []
        self._seq = 0
        self._recorder = None
        if recorder_path:
            self.record_to(recorder_path)

    def record_to(self, path: Path) -> None:
        """Append every published event (JSON Lines) to ``path`` from now on."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            if self._recorder:
                self._recorder.close()
            self._recorder = open(path, "a", encoding="utf-8")
            for event in self._history:  # include what happened before recording started
                self._recorder.write(json.dumps(event, ensure_ascii=False) + "\n")
            self._recorder.flush()

    def publish(self, event: dict) -> dict:
        with self._lock:
            self._seq += 1
            event = {**event, "seq": self._seq}
            event.setdefault("ts", time.time())
            self._history.append(event)
            if self._recorder:
                self._recorder.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")
                self._recorder.flush()
            subscribers = list(self._subscribers)
        for fn in subscribers:
            try:
                fn(event)
            except Exception:  # a broken subscriber must never stop the session
                pass
        return event

    def subscribe(self, fn: Subscriber) -> Callable[[], None]:
        with self._lock:
            self._subscribers.append(fn)

        def unsubscribe() -> None:
            with self._lock:
                if fn in self._subscribers:
                    self._subscribers.remove(fn)

        return unsubscribe

    def snapshot(self) -> list[dict]:
        with self._lock:
            return list(self._history)

    def reset(self) -> None:
        with self._lock:
            self._history.clear()
            self._seq = 0
