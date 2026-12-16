#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec gz sim -r "$@" worlds/resq_city.sdf
