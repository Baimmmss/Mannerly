#!/bin/sh
# Crashes if another copy is running in the same folder, like `tox` does.
if [ $# -eq 0 ]; then
  mkdir busy 2>/dev/null || { echo "Traceback (most recent call last):" >&2; exit 1; }
  sleep 1
  rmdir busy
fi
echo "Usage: loner"
