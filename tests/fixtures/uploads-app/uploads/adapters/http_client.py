import time
import urllib.request


class HttpTransport:
    def __init__(self, base_url):
        self._base_url = base_url

    def send(self, upload):
        for attempt in range(3):
            try:
                request = urllib.request.Request(self._base_url + "/files", data=upload.data, method="PUT")
                with urllib.request.urlopen(request, timeout=30) as response:
                    return Result(ok=200 <= response.status < 300)
            except OSError:
                time.sleep(2)
        return Result(ok=False)


class Result:
    def __init__(self, ok):
        self.ok = ok
