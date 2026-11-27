#!/bin/sh
# Install or remove the Everforest themes on OPNsense without pkg.
#
# Usage (as root on the OPNsense shell, in the unpacked release folder):
#   sh install.sh              copy the themes to /usr/local/opnsense/www/themes
#   sh install.sh --uninstall  remove them again
#
# pkg does not know about files installed this way. Prefer the .pkg file
# from the release page: pkg add <URL of os-theme-everforest-*.pkg>

set -eu

THEMES_DIR=/usr/local/opnsense/www/themes
SRC_DIR=$(cd "$(dirname "$0")" && pwd)/src/opnsense/www/themes
THEMES="everforest-dark everforest-light everforest-auto"

if [ "$(id -u)" -ne 0 ]; then
    echo "Run this script as root." >&2
    exit 1
fi
if [ ! -d "$THEMES_DIR" ]; then
    echo "$THEMES_DIR not found. Is this an OPNsense system?" >&2
    exit 1
fi
if pkg info -e os-theme-everforest 2>/dev/null; then
    echo "The package os-theme-everforest is installed. Use pkg to update or remove it." >&2
    exit 1
fi

case "${1:-}" in
--uninstall)
    for t in $THEMES; do
        rm -rf "${THEMES_DIR:?}/$t"
        echo "Removed $THEMES_DIR/$t"
    done
    echo "If one of these themes was selected, OPNsense now uses its default theme."
    ;;
"")
    for t in $THEMES; do
        if [ ! -d "$SRC_DIR/$t" ]; then
            echo "$SRC_DIR/$t not found. Run this script from the unpacked release folder." >&2
            exit 1
        fi
    done
    for t in $THEMES; do
        rm -rf "${THEMES_DIR:?}/$t"
        cp -R "$SRC_DIR/$t" "$THEMES_DIR/$t"
        find "$THEMES_DIR/$t" -type d -exec chmod 755 {} +
        find "$THEMES_DIR/$t" -type f -exec chmod 644 {} +
        echo "Installed $THEMES_DIR/$t"
    done
    echo "Select the theme under System > Settings > General > Theme."
    ;;
*)
    echo "usage: $0 [--uninstall]" >&2
    exit 1
    ;;
esac
