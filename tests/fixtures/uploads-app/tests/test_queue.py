import unittest
from types import SimpleNamespace

from tests.fakes import FakeAnalytics, FakeClock, FakeTransport
from uploads.core.queue import UploadQueue


def upload(upload_id="u1"):
    return SimpleNamespace(id=upload_id, attempts=0)


class UploadQueueTests(unittest.TestCase):
    def test_failed_attempt_is_retried_after_backoff(self):
        clock = FakeClock()
        transport = FakeTransport([SimpleNamespace(ok=False), SimpleNamespace(ok=True)])
        queue = UploadQueue(transport, clock, FakeAnalytics())
        queue.enqueue(upload())
        clock.advance(1.0)
        self.assertEqual(transport.sent, ["u1", "u1"])

    def test_cancel_tracks_attempts(self):
        analytics = FakeAnalytics()
        queue = UploadQueue(FakeTransport([SimpleNamespace(ok=False)]), FakeClock(), analytics)
        queue.enqueue(upload())
        queue.cancel("u1")
        self.assertEqual(analytics.events, [("upload_cancelled", {"upload_id": "u1", "attempts": 1})])
