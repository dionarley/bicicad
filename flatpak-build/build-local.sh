#!/usr/bin/env bash
# Empacota e instala o bicicad como Flatpak do usuário SEM o SDK do Flatpak.
#
# O runtime org.freedesktop.Platform 26.08 já traz Python 3.14 e as bibliotecas
# X11/XCB; empacotamos apenas a wheel abi3 do PySide6-Essentials + o código do
# bicicad dentro de /app e exportamos com `flatpak build-export`.
#
# Uso: ./flatpak-build/build-local.sh
# Requer: uv, flatpak, runtime org.freedesktop.Platform/x86_64/26.08 instalado.

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${BICICAD_FLATPAK_WORK:-/tmp/opencode/bicicad-flatpak}"
APP_ID="com.dionarley.bicicad"
PY_TAG="python3.14"
PYSIDE_VERSION="6.12.1"

BUILD="$WORK/builddir"
SITE_STAGE="$WORK/site"
REPO="$WORK/repo"
SP="$BUILD/files/lib/$PY_TAG/site-packages"

rm -rf "$BUILD" "$SITE_STAGE" "$REPO"
mkdir -p "$BUILD/files/bin" "$SP" \
    "$BUILD/files/share/applications" \
    "$BUILD/files/share/icons/hicolor/scalable/apps"

echo "==> Baixando PySide6-Essentials $PYSIDE_VERSION (wheel abi3)"
uv pip install --python python3 --target "$SITE_STAGE" --no-cache \
    "PySide6-Essentials==$PYSIDE_VERSION" >/dev/null

echo "==> Montando /app (subset necessário do PySide6)"
mkdir -p "$SP/PySide6/Qt/lib" "$SP/PySide6/Qt/plugins/platforms" "$SP/shiboken6"
cp "$SITE_STAGE"/PySide6/{__init__.py,_config.py,_git_pyside_version.py,PySide6_Essentials.json,py.typed} "$SP/PySide6/"
cp "$SITE_STAGE"/PySide6/{QtCore,QtGui,QtWidgets,QtDBus}.abi3.so "$SP/PySide6/"
cp "$SITE_STAGE"/PySide6/libpyside6.abi3.so.6.12 "$SP/PySide6/"

for lib in \
    libQt6Core.so.6 libQt6Gui.so.6 libQt6Widgets.so.6 libQt6DBus.so.6 \
    libQt6XcbQpa.so.6 libQt6WaylandClient.so.6 libQt6OpenGL.so.6 \
    libQt6Svg.so.6 libQt6Network.so.6 \
    libicui18n.so.73 libicuuc.so.73 libicudata.so.73; do
    cp "$SITE_STAGE/PySide6/Qt/lib/$lib" "$SP/PySide6/Qt/lib/"
done
cp "$SITE_STAGE"/PySide6/Qt/lib/libQt6Wayland*Client*.so.6 "$SP/PySide6/Qt/lib/" 2>/dev/null || true

for plugin in libqxcb.so libqoffscreen.so libqminimal.so libqwayland.so; do
    cp "$SITE_STAGE/PySide6/Qt/plugins/platforms/$plugin" "$SP/PySide6/Qt/plugins/platforms/"
done
for dir in xcbglintegrations platforminputcontexts platformthemes \
    wayland-shell-integration wayland-decoration-client \
    wayland-graphics-integration-client imageformats iconengines; do
    if [ -d "$SITE_STAGE/PySide6/Qt/plugins/$dir" ]; then
        mkdir -p "$SP/PySide6/Qt/plugins/$dir"
        cp "$SITE_STAGE/PySide6/Qt/plugins/$dir/"*.so "$SP/PySide6/Qt/plugins/$dir/" 2>/dev/null || true
    fi
done

cp "$SITE_STAGE"/shiboken6/{__init__.py,_config.py,_git_shiboken_module_version.py,py.typed,Shiboken.abi3.so,libshiboken6.abi3.so.6.12} "$SP/shiboken6/"

echo "==> Copiando o bicicad"
cp -a "$ROOT/src/bicicad" "$SP/bicicad"
find "$SP" -name '__pycache__' -type d -prune -exec rm -rf {} +

cat > "$BUILD/files/bin/bicicad-gui" <<EOF
#!/bin/sh
export PYTHONPATH="/app/lib/$PY_TAG/site-packages\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m bicicad.gui_app "\$@"
EOF
chmod 755 "$BUILD/files/bin/bicicad-gui"

cp "$ROOT/com.dionarley.bicicad.desktop" "$BUILD/files/share/applications/"
cat > "$BUILD/files/share/icons/hicolor/scalable/apps/$APP_ID.svg" <<'EOF'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <circle cx="16" cy="44" r="10" fill="none" stroke="#222" stroke-width="3"/>
  <circle cx="48" cy="44" r="10" fill="none" stroke="#222" stroke-width="3"/>
  <path d="M16 44 L27 26 L42 26 L48 44 M27 26 L33 44 L16 44 M42 26 L33 44" fill="none" stroke="#c0392b" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M41 22 L45 18 M26 24 L24 19" stroke="#222" stroke-width="3" stroke-linecap="round"/>
</svg>
EOF

cat > "$BUILD/metadata" <<EOF
[Application]
name=$APP_ID
runtime=org.freedesktop.Platform/x86_64/26.08
sdk=org.freedesktop.Sdk/x86_64/26.08
command=bicicad-gui
EOF

echo "==> Finalizando com flatpak build-finish"
flatpak build-finish \
    --command=bicicad-gui \
    --socket=wayland --socket=fallback-x11 --socket=x11 \
    --share=ipc --device=dri \
    "$BUILD" >/dev/null

echo "==> Exportando repositório local e instalando (usuário)"
mkdir -p "$REPO/objects" "$REPO/refs/heads" "$REPO/refs/remotes" "$REPO/state" "$REPO/extensions"
cat > "$REPO/config" <<'EOF'
[core]
repo_version=1
mode=archive-z2
min-free-space-size=50MB
min-free-space-percent=0
EOF
flatpak build-export --arch=x86_64 "$REPO" "$BUILD" master >/dev/null
flatpak build-update-repo "$REPO" >/dev/null
flatpak install --user -y --reinstall "$REPO" "$APP_ID" >/dev/null

echo "==> Smoke test offscreen"
flatpak run --env=QT_QPA_PLATFORM=offscreen "$APP_ID" --smoke-test

echo "OK: instale/execute com: flatpak run $APP_ID"
