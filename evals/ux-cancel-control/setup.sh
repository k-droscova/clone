#!/usr/bin/env bash
# Copy the shared fixture repo into the run's working directory.
set -euo pipefail
cp -R "$(cd "$(dirname "$0")/../../tests/fixtures/uploads-app" && pwd)/." .
