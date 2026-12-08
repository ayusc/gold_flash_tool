#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
DIST_DIR="${PROJECT_DIR}/dist"
BUILD_DIR="${PROJECT_DIR}/build"
ARCH_LABEL="${1:-$(uname -m)}"
APP_PATH="${DIST_DIR}/GoldFlashTool.app"
DMG_STAGE="${BUILD_DIR}/dmg_stage"
DMG_OUT="${DIST_DIR}/GoldFlashTool-macOS-${ARCH_LABEL}.dmg"

if [ ! -d "${APP_PATH}" ]; then
    echo "Error: ${APP_PATH} does not exist. Run PyInstaller first!"
    exit 1
fi

echo "=== Packaging Gold Flash Tool into macOS DMG (${ARCH_LABEL}) ==="

codesign --force --deep --sign - "${APP_PATH}" >/dev/null 2>&1 || true

rm -rf "${DMG_STAGE}" "${DMG_OUT}"
mkdir -p "${DMG_STAGE}"
cp -R "${APP_PATH}" "${DMG_STAGE}/GoldFlashTool.app"
ln -s /Applications "${DMG_STAGE}/Applications"

hdiutil create \
    -volname "Gold Flash Tool" \
    -srcfolder "${DMG_STAGE}" \
    -ov \
    -format UDZO \
    "${DMG_OUT}"

rm -rf "${DMG_STAGE}"
ls -lh "${DMG_OUT}"
