from .retry import RetryPolicy

CANCELLED_EVENT = "upload_cancelled"


class UploadQueue:
    def __init__(self, transport, clock, analytics, policy=None):
        self._transport = transport
        self._clock = clock
        self._analytics = analytics
        self._policy = policy or RetryPolicy()
        self._pending = {}
        self._scheduled = {}

    def enqueue(self, upload):
        self._pending[upload.id] = upload
        self._attempt(upload, attempt=1)

    def cancel(self, upload_id):
        upload = self._pending.pop(upload_id, None)
        if upload is not None:
            self._analytics.track(CANCELLED_EVENT, {"upload_id": upload_id, "attempts": upload.attempts})

    def _attempt(self, upload, attempt):
        upload.attempts = attempt
        result = self._transport.send(upload)
        if result.ok:
            self._pending.pop(upload.id, None)
            return
        delay = self._policy.next_delay(attempt)
        if delay is not None:
            # Bug: the scheduled retry still runs after cancel(), because it is not checked here.
            self._scheduled[upload.id] = self._clock.call_later(delay, lambda: self._attempt(upload, attempt + 1))
