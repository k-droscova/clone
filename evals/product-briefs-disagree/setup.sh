#!/usr/bin/env bash
# Copy the shared fixture repo into the run's working directory, then the case's own files, if it has any.
set -euo pipefail
cp -R "$(cd "$(dirname "$0")/../../tests/fixtures/uploads-app" && pwd)/." .
if [ -d "$(dirname "$0")/files" ]; then cp -R "$(dirname "$0")/files/." .; fi
