#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
APPDIR="${PROJECT_DIR}/build/AppDir"
DIST_DIR="${PROJECT_DIR}/dist"
if [ -x "${HOME}/.local/bin/appimagetool" ]; then
    APPIMAGE_TOOL="${HOME}/.local/bin/appimagetool"
elif [ -x "/tmp/appimagetool-extracted/AppRun" ]; then
    APPIMAGE_TOOL="/tmp/appimagetool-extracted/AppRun"
else
    APPIMAGE_TOOL="appimagetool"
fi

echo "=== Packaging GOLD FLASH TOOL into Linux AppImage ==="

if [ ! -d "${DIST_DIR}/gold_flash_tool" ]; then
    echo "Error: ${DIST_DIR}/gold_flash_tool does not exist. Run PyInstaller first!"
    exit 1
fi

rm -rf "${APPDIR}"
mkdir -p "${APPDIR}/usr/bin"
mkdir -p "${APPDIR}/usr/share/pixmaps"
mkdir -p "${APPDIR}/usr/share/applications"
mkdir -p "${APPDIR}/usr/share/metainfo"
mkdir -p "${APPDIR}/usr/share/icons/hicolor/256x256/apps"
mkdir -p "${APPDIR}/usr/share/icons/hicolor/128x128/apps"
mkdir -p "${APPDIR}/usr/share/icons/hicolor/48x48/apps"
mkdir -p "${APPDIR}/usr/share/icons/hicolor/32x32/apps"

cp -r "${DIST_DIR}/gold_flash_tool/"* "${APPDIR}/usr/bin/"

mkdir -p "${APPDIR}/usr/bin/assets"
cp -r "${PROJECT_DIR}/assets/"* "${APPDIR}/usr/bin/assets/"
if [ -d "${APPDIR}/usr/bin/_internal" ]; then
    mkdir -p "${APPDIR}/usr/bin/_internal/assets"
    cp -r "${PROJECT_DIR}/assets/"* "${APPDIR}/usr/bin/_internal/assets/"
fi

cp "${SCRIPT_DIR}/io.github.ayusc.gold_flash_tool.desktop" "${APPDIR}/"
cp "${SCRIPT_DIR}/io.github.ayusc.gold_flash_tool.desktop" "${APPDIR}/usr/share/applications/"
cp "${SCRIPT_DIR}/io.github.ayusc.gold_flash_tool.appdata.xml" "${APPDIR}/usr/share/metainfo/"
cp "${PROJECT_DIR}/assets/icon.png" "${APPDIR}/gold_flash_tool.png"
cp "${PROJECT_DIR}/assets/icon.png" "${APPDIR}/.DirIcon"
cp "${PROJECT_DIR}/assets/icon.png" "${APPDIR}/usr/share/pixmaps/gold_flash_tool.png"
cp "${PROJECT_DIR}/assets/icon.png" "${APPDIR}/usr/share/icons/hicolor/256x256/apps/gold_flash_tool.png"
cp "${PROJECT_DIR}/assets/icon.png" "${APPDIR}/usr/share/icons/hicolor/128x128/apps/gold_flash_tool.png"
cp "${PROJECT_DIR}/assets/icon.png" "${APPDIR}/usr/share/icons/hicolor/48x48/apps/gold_flash_tool.png"
cp "${PROJECT_DIR}/assets/icon.png" "${APPDIR}/usr/share/icons/hicolor/32x32/apps/gold_flash_tool.png"

cat << 'EOF' > "${APPDIR}/AppRun"
#!/bin/sh
SELF=$(readlink -f "$0")
HERE=${SELF%/*}
export PATH="${HERE}/usr/bin:${PATH}"
export LD_LIBRARY_PATH="${HERE}/usr/bin:${HERE}/usr/bin/_internal:${HERE}/usr/lib:${LD_LIBRARY_PATH}"
export PYTHONHOME="${HERE}/usr/bin"
export XDG_DATA_DIRS="${HERE}/usr/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
exec "${HERE}/usr/bin/gold_flash_tool" "$@"
EOF
chmod +x "${APPDIR}/AppRun"

echo "Creating AppImage using appimagetool..."
rm -f "${DIST_DIR}/GoldFlashTool-x86_64.AppImage"
ARCH=x86_64 "${APPIMAGE_TOOL}" "${APPDIR}" "${DIST_DIR}/GoldFlashTool-x86_64.AppImage"

echo "AppImage created successfully at ${DIST_DIR}/GoldFlashTool-x86_64.AppImage"
chmod +x "${DIST_DIR}/GoldFlashTool-x86_64.AppImage"
ls -lh "${DIST_DIR}/GoldFlashTool-x86_64.AppImage"
