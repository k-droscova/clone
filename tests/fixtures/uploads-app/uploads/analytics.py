class Analytics:
    """Sends product analytics events. Dashboards read the event names and property keys."""

    def __init__(self, sink):
        self._sink = sink

    def track(self, name, properties):
        self._sink.send({"event": name, "properties": properties})
