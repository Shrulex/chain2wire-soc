#!/bin/sh
set -eu

# Trace only network connect attempts. The trace file lives on the bounded
# container tmpfs and is copied out by the trusted host controller after exit.
printf 'CHAIN2WIRE_STRACE_BEGIN\\n'\nexec strace -f -qq -e trace=connect -- python -B /opt/worker/fixture.py "$@"
