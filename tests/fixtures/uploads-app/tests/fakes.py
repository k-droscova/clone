class FakeClock:
    def __init__(self):
        self.now = 0.0
        self._calls = []

    def call_later(self, delay, callback):
        self._calls.append((self.now + delay, callback))
        return len(self._calls) - 1

    def advance(self, seconds):
        self.now += seconds
        due = [c for c in self._calls if c[0] <= self.now]
        self._calls = [c for c in self._calls if c[0] > self.now]
        for _, callback in due:
            callback()


class FakeTransport:
    def __init__(self, results):
        self._results = list(results)
        self.sent = []

    def send(self, upload):
        self.sent.append(upload.id)
        return self._results.pop(0)


class FakeAnalytics:
    def __init__(self):
        self.events = []

    def track(self, name, properties):
        self.events.append((name, properties))
