#!/usr/bin/env bash
# Build the sheetkernel binary against an OpenCascade install.
#   OCCT_DIR=/path/to/occt/install kernel/build.sh
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"   # run as `sh kernel/build.sh`: carry on in bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
# scripts/bootstrap.sh puts it in .occt/install (Linux); on a Mac, Homebrew's opencascade is found by itself.
if [ -z "${OCCT_DIR:-}" ] && [ ! -d "$here/../.occt/install/lib" ] && command -v brew >/dev/null 2>&1; then
  OCCT_DIR=$(brew --prefix opencascade 2>/dev/null || true)
fi
OCCT_DIR=${OCCT_DIR:-$here/../.occt/install}
[ -d "$OCCT_DIR/lib" ] || { echo "no OpenCascade at $OCCT_DIR; run scripts/bootstrap.sh" >&2; exit 1; }
inc="$OCCT_DIR/include/opencascade"
lib=$(cd "$OCCT_DIR/lib" && pwd)
mkdir -p "$here/build"
libs=(TKDESTL TKDESTEP TKDE TKXCAF TKVCAF TKV3d TKService TKCAF TKLCAF TKCDF TKXSBase
      TKHLR TKMesh TKOffset TKFillet TKFeat TKBool TKBO TKPrim TKShHealing TKTopAlgo
      TKGeomAlgo TKBRep TKGeomBase TKG3d TKG2d TKMath TKernel)
rpath="-Wl,--disable-new-dtags,-rpath,$lib"
[ "$(uname -s)" = Darwin ] && rpath="-Wl,-rpath,$lib"   # Apple's linker has no dtags
${CXX:-c++} -O2 -std=c++17 -Wall -Wextra -Wno-unused-parameter -I"$inc" \
    "$here/sheetkernel.cpp" -o "$here/build/sheetkernel" \
    -L"$lib" "$rpath" "${libs[@]/#/-l}" -lpthread
echo "built $here/build/sheetkernel"
# The renderer's inner loop (qfold/render.py loads it; without it the pictures are the same, minutes slower).
# -ffp-contract=off: no fused multiply-add, so it rounds as numpy does.
# Never a reason for the build to fail: without a C compiler the renders are only slower.
if ${CC:-cc} -O2 -ffp-contract=off -shared -fPIC "$here/raster.c" -o "$here/build/libqraster.so" -lm; then
  echo "built $here/build/libqraster.so"
else
  rm -f "$here/build/libqraster.so"
  echo "no libqraster.so (no C compiler?): renders use the Python loop, the same pictures, slower" >&2
fi
