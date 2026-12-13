#!/usr/bin/env bash
# Build Apps: the HMI plugin (libApps.so -> Apps), check its imports against the firmware, stage the plugin folder.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
source vendor/nbte/c/qnx-build.sh
qnx_plugin build/Apps libApps.so src/apps_app.cpp
PYTHONPATH=vendor python3 -m nbte.check_symbols --no-probe "$PWD/build/Apps" | tail -n 2 || true
OUT=${1:-../../packages/Apps}
mkdir -p "$OUT"
cp build/Apps res/Apps.xml res/Apps.manifest res/nbtapp.ini "$OUT/"
sed -n 's/^#define APPS_VERSION "\(.*\)"/\1/p' src/apps_app.cpp | tail -n 1 > "$OUT/version.txt"
chmod 755 "$OUT/Apps"
echo "staged in $OUT"
