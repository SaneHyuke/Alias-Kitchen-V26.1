#!/usr/bin/env bash
# Empacota a saída do PyInstaller (dist/ALIAS-KITCHEN) em um .deb.
set -euo pipefail

VERSION="${1:-26.1}"
ARCH="amd64"
PKG_NAME="alias-kitchen"
DIST_DIR="dist"
APP_NAME="ALIAS-KITCHEN"
APP_DIR="${DIST_DIR}/${APP_NAME}"
STAGE="build/deb-qt/${PKG_NAME}_${VERSION}_${ARCH}"

if [ ! -d "$APP_DIR" ]; then
  echo "ERROR: $APP_DIR não encontrado. Rode antes: pyinstaller --noconfirm --clean --windowed --name $APP_NAME main.py" >&2
  exit 1
fi

rm -rf "$STAGE"
mkdir -p "$STAGE/DEBIAN" \
         "$STAGE/opt/alias-kitchen" \
         "$STAGE/usr/share/applications" \
         "$STAGE/usr/share/icons/hicolor/256x256/apps" \
         "$STAGE/usr/share/pixmaps" \
         "$STAGE/usr/bin" \
         "$DIST_DIR"

cp -r "$APP_DIR"/* "$STAGE/opt/alias-kitchen/"
chmod +x "$STAGE/opt/alias-kitchen/$APP_NAME"

cat > "$STAGE/DEBIAN/control" <<EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: ${ARCH}
Maintainer: SaneHyuke <sanehyuke@users.noreply.github.com>
Depends: libgtk-3-0, libgl1, libegl1, libxkbcommon-x11-0, libdbus-1-3, libfontconfig1, libglib2.0-0
Description: ALIAS KITCHEN - Android ROM kitchen (Flet desktop)
 A modern ROM kitchen for extracting, modifying and building Android firmware.
EOF

cat > "$STAGE/usr/share/applications/alias-kitchen.desktop" <<EOF
[Desktop Entry]
Name=ALIAS KITCHEN
Comment=Android ROM kitchen
Exec=/usr/bin/alias-kitchen
Icon=alias-kitchen
Terminal=false
Type=Application
Categories=Utility;Development;
StartupWMClass=ALIAS-KITCHEN
EOF

cat > "$STAGE/usr/bin/alias-kitchen" <<EOF
#!/usr/bin/env bash
cd /opt/alias-kitchen
exec /opt/alias-kitchen/${APP_NAME} "\$@"
EOF
chmod 755 "$STAGE/usr/bin/alias-kitchen"

if [ -f "assets/icons/alias-kitchen.png" ]; then
  cp assets/icons/alias-kitchen.png "$STAGE/usr/share/icons/hicolor/256x256/apps/alias-kitchen.png"
  cp assets/icons/alias-kitchen.png "$STAGE/usr/share/pixmaps/alias-kitchen.png"
fi

dpkg-deb --build "$STAGE" "$DIST_DIR/${PKG_NAME}_${VERSION}_${ARCH}.deb"
echo "Built $DIST_DIR/${PKG_NAME}_${VERSION}_${ARCH}.deb"
