#!/bin/bash
set -eu
if [ "$#" -ne 2 ] || [ "$1" != "--tier" ]; then
    echo "Expected --tier light, medium, or heavy" >&2
    exit 2
fi
exec /usr/local/bin/python3 /opt/stress/method/workload.py web-artifacts-builder "$2"
