import json

STATE_VERSION = 2


def save(path, uploads):
    data = {"version": STATE_VERSION, "uploads": [
        {"id": u.id, "name": u.name, "attempts": u.attempts, "status": u.status} for u in uploads
    ]}
    path.write_text(json.dumps(data))


def load(path):
    data = json.loads(path.read_text())
    if data.get("version") != STATE_VERSION:
        raise ValueError("unsupported state version")
    return data["uploads"]
