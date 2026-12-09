#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
APP_NAME="Secret Holder"
BUNDLE_ID="local.secretholder"
BUILD_DIR="$PROJECT_ROOT/build"
DIST_DIR="$PROJECT_ROOT/dist"
INSTALL=0

usage() {
    cat <<USAGE
Usage: $(basename "$0") [-h] [--install]

Builds "$APP_NAME.app" into dist/ with PyInstaller.

  --install   copy the built app into /Applications (replaces an existing copy)
  -h, --help  show this help
USAGE
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        -h|--help) usage; exit 0 ;;
        --install) INSTALL=1; shift ;;
        *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
    esac
done

cd "$PROJECT_ROOT"
uv sync --quiet

rm -rf "$BUILD_DIR/AppIcon.iconset" "$BUILD_DIR/AppIcon.icns"
uv run python "$SCRIPT_DIR/render_app_icon.py" "$BUILD_DIR/AppIcon.iconset"
iconutil -c icns "$BUILD_DIR/AppIcon.iconset" -o "$BUILD_DIR/AppIcon.icns"

uv run pyinstaller \
    --noconfirm \
    --clean \
    --log-level WARN \
    --windowed \
    --name "$APP_NAME" \
    --icon "$BUILD_DIR/AppIcon.icns" \
    --osx-bundle-identifier "$BUNDLE_ID" \
    --add-data "$PROJECT_ROOT/secret_holder/ui/icons:secret_holder/ui/icons" \
    --add-data "$PROJECT_ROOT/secret_holder/ui/theme.qss:secret_holder/ui" \
    --distpath "$DIST_DIR" \
    --workpath "$BUILD_DIR/pyinstaller" \
    --specpath "$BUILD_DIR" \
    "$PROJECT_ROOT/secret_holder/__main__.py"

APP_PATH="$DIST_DIR/$APP_NAME.app"
/usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName $APP_NAME" "$APP_PATH/Contents/Info.plist" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :CFBundleDisplayName string $APP_NAME" "$APP_PATH/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :LSApplicationCategoryType string public.app-category.developer-tools" "$APP_PATH/Contents/Info.plist" 2>/dev/null || true
codesign --force --deep --sign - "$APP_PATH" >/dev/null 2>&1
echo "Built: $APP_PATH"

if [[ $INSTALL -eq 1 ]]; then
    rm -rf "/Applications/$APP_NAME.app"
    ditto "$APP_PATH" "/Applications/$APP_NAME.app"
    echo "Installed: /Applications/$APP_NAME.app"
fi
