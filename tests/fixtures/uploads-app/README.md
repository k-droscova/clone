# Uploads

A small service that uploads files in the background and shows progress in the web app.

## Product rules

- Uploads retry failed attempts with backoff, up to the limit in `RetryPolicy`.
- Cancelled uploads are removed from the queue and are never retried, not even later.
- The upload history lists completed and failed uploads, newest first.
- Progress is shown per file. A failed upload shows "Failed" and a Retry action.
