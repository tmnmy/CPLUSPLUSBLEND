#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export MG_TEST="$(mktemp -d "${TMPDIR:-/tmp}/cppblend.XXXXXXXX")"
export BLENDER_USER_SCRIPTS="$MG_TEST/scripts"
export BLENDER_USER_CONFIG="$MG_TEST/config"
mkdir -p "$BLENDER_USER_SCRIPTS/addons" "$BLENDER_USER_CONFIG"
echo "Test Blender $MG_TEST"
trap 'if [[ -f "$MG_TEST/result.log" ]]; then cat "$MG_TEST/result.log"; fi' EXIT
export CPLUSPLUSBLEND_PYTHON="${CPLUSPLUSBLEND_PYTHON:-$(command -v python3)}"
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" \
  --background --factory-startup --python-exit-code 1 --python "$PWD/MotionBridgeV2/test_roundtrip.py"
test -s "$MG_TEST/tests.json"
cat "$MG_TEST/tests.json"
