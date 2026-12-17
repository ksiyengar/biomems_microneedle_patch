#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export TMPDIR="$PWD"
clang++ -std=c++17 -O3 -ffast-math -mcpu=native -shared -fPIC layers.cpp -o layers.dylib
python -B cutaway.py "$@"
