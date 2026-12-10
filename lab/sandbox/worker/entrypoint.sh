#!/bin/sh
set -eu

# Emit a marker and stream strace's connect records to Docker logs. The
# controller captures those logs before destroying the container; tmpfs
# contents are not expected to survive container exit.
printf 'CHAIN2WIRE_STRACE_BEGIN\\n'
exec strace -f -qq -e trace=connect -- python -B /opt/worker/fixture.py "$@"
