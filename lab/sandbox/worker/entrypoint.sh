#!/bin/sh
set -eu

# Trace only network connect attempts. The trace file lives on the bounded
# container tmpfs and is copied out by the trusted host controller after exit.
exec strace -f -qq -e trace=connect -o /tmp/strace.log --   python -B /opt/worker/fixture.py "$@"
