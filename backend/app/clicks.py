"""Records clicks off the request path: redirects only touch memory."""
import logging
import threading
from collections import Counter

BUCKET_SECONDS = 900
log = logging.getLogger(__name__)


class ClickRecorder:
    def __init__(self, repo, interval: float = 0.5):
        self.repo = repo
        self.interval = interval
        self._pending: Counter = Counter()
        self._lock = threading.Lock()
        self._flush_lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None

    def record(self, link_id: int, at: float) -> None:
        bucket = int(at) // BUCKET_SECONDS * BUCKET_SECONDS
        with self._lock:
            self._pending[(link_id, bucket)] += 1

    def flush(self) -> None:
        with self._flush_lock:
            with self._lock:
                batch, self._pending = self._pending, Counter()
            if not batch:
                return
            try:
                self.repo.add_clicks(batch)
            except Exception:
                log.exception("Could not save clicks; will retry")
                with self._lock:
                    self._pending.update(batch)

    def start(self) -> None:
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
        self.flush()

    def _run(self) -> None:
        while not self._stop.wait(self.interval):
            self.flush()
