#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
APP_NAME="Secret Holder"
BUNDLE_ID="local.secretholder"
BUILD_DIR="$PROJECT_ROOT/build"
DIST_DIR="$PROJECT_ROOT/dist"
TOTAL_STEPS=5
INSTALL=0
VERBOSE=0
STARTED_AT=$SECONDS

usage() {
    cat <<USAGE
Usage: $(basename "$0") [-h] [--install] [--verbose]

Builds "$APP_NAME.app" into dist/ with PyInstaller.
The first run downloads Python 3.13 and about 150 MB of packages.

  --install   copy the built app into /Applications (replaces an existing copy)
  --verbose   show the full PyInstaller log
  -h, --help  show this help
USAGE
}

step() {
    local number="$1"
    local message="$2"
    local elapsed=$((SECONDS - STARTED_AT))
    printf '\n[%s/%s] %s  (%ss)\n' "$number" "$TOTAL_STEPS" "$message" "$elapsed"
}

fail() {
    printf '\nError: %s\n' "$1" >&2
    exit 1
}

check_requirements() {
    [[ "$(uname -s)" == "Darwin" ]] || fail "the app can only be built on macOS"
    command -v uv >/dev/null 2>&1 || fail "uv not found. Install it: curl -LsSf https://astral.sh/uv/install.sh | sh"
    xcode-select -p >/dev/null 2>&1 || fail "Command Line Tools are missing (PyInstaller needs install_name_tool). Install them: xcode-select --install"
    xcrun --find install_name_tool >/dev/null 2>&1 || fail "install_name_tool is unavailable. Reinstall Command Line Tools: xcode-select --install"
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        -h|--help) usage; exit 0 ;;
        --install) INSTALL=1; shift ;;
        --verbose) VERBOSE=1; shift ;;
        *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
    esac
done

cd "$PROJECT_ROOT"

step 1 "Checking requirements"
check_requirements
echo "macOS $(sw_vers -productVersion), $(uname -m), $(uv --version)"

step 2 "Installing Python and dependencies (first run downloads ~150 MB)"
uv sync

step 3 "Rendering the app icon"
rm -rf "$BUILD_DIR/AppIcon.iconset" "$BUILD_DIR/AppIcon.icns"
uv run python "$SCRIPT_DIR/render_app_icon.py" "$BUILD_DIR/AppIcon.iconset"
iconutil -c icns "$BUILD_DIR/AppIcon.iconset" -o "$BUILD_DIR/AppIcon.icns"

step 4 "Building the bundle with PyInstaller (usually 1-3 minutes)"
PYINSTALLER_LOG_LEVEL="WARN"
[[ $VERBOSE -eq 1 ]] && PYINSTALLER_LOG_LEVEL="INFO"
uv run pyinstaller \
    --noconfirm \
    --clean \
    --log-level "$PYINSTALLER_LOG_LEVEL" \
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

step 5 "Finishing Info.plist and signing"
APP_PATH="$DIST_DIR/$APP_NAME.app"
INFO_PLIST="$APP_PATH/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName $APP_NAME" "$INFO_PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :CFBundleDisplayName string $APP_NAME" "$INFO_PLIST"
/usr/libexec/PlistBuddy -c "Add :LSApplicationCategoryType string public.app-category.developer-tools" "$INFO_PLIST" 2>/dev/null || true
codesign --force --deep --sign - "$APP_PATH"
printf '\nBuilt: %s  (%ss)\n' "$APP_PATH" "$((SECONDS - STARTED_AT))"

if [[ $INSTALL -eq 1 ]]; then
    rm -rf "/Applications/$APP_NAME.app"
    ditto "$APP_PATH" "/Applications/$APP_NAME.app"
    echo "Installed: /Applications/$APP_NAME.app"
fi
