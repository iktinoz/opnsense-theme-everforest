#!/bin/sh
# Copy the theme sources of an OPNsense core release into scss/vendor/opnsense-core.
#
# Usage: scripts/update-core.sh <core tag>, for example: scripts/update-core.sh 26.7.10
# After that, run scripts/build.py --report and check the new color mapping.

set -eu

TAG=${1:?usage: $0 <opnsense core tag>}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
VENDOR="$ROOT/scss/vendor/opnsense-core"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

git -c advice.detachedHead=false clone -q --depth 1 --branch "$TAG" --filter=blob:none --sparse \
    https://github.com/opnsense/core.git "$TMP/core"
git -C "$TMP/core" sparse-checkout set --no-cone \
    /src/opnsense/www/themes/ /src/opnsense/www/css/ /LICENSE
COMMIT=$(git -C "$TMP/core" log -1 --format='%H (%cs)')
T="$TMP/core/src/opnsense/www/themes"
C="$TMP/core/src/opnsense/www/css"

rm -rf "$VENDOR/dark" "$VENDOR/light" "$VENDOR/auto"
mkdir -p "$VENDOR/dark/css" "$VENDOR/dark/images" "$VENDOR/light/css" \
    "$VENDOR/light/images" "$VENDOR/auto"

cp -R "$T/opnsense-dark/assets/stylesheets" "$VENDOR/dark/"
cp "$T/opnsense-dark/build/css/jquery.bootgrid.css" "$T/opnsense-dark/build/css/nv.d3.css" \
    "$T/opnsense-dark/build/css/tokenize2.css" "$VENDOR/dark/css/"
cp "$T/opnsense-dark/build/images/"* "$VENDOR/dark/images/"

cp -R "$T/opnsense/assets/stylesheets" "$VENDOR/light/"
rm -rf "$VENDOR/light/stylesheets/bootstrap-select"
cp "$T/opnsense/build/css/tokenize2.css" "$C/bootstrap-select.css" "$C/dns-overview.css" \
    "$C/jquery.bootgrid.css" "$C/nv.d3.css" "$VENDOR/light/css/"
cp "$T/opnsense/build/images/"* "$VENDOR/light/images/"

cp "$T/opnsense-auto/build/js/theme.js" "$VENDOR/auto/"
cp "$TMP/core/LICENSE" "$VENDOR/LICENSE.opnsense-core"
cp "$T/opnsense/LICENSE" "$VENDOR/LICENSE.bootstrap-select"

sed -i.bak -e "s|^Tag: .*|Tag:     $TAG|" -e "s|^Commit: .*|Commit:  $COMMIT|" "$VENDOR/VERSION"
rm -f "$VENDOR/VERSION.bak"
echo "Vendored opnsense/core $TAG, commit $COMMIT."
echo "Next: check for new files in the core theme folders, then run scripts/build.py --report."
