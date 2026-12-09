import argparse
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QGuiApplication

from secret_holder.ui.app_icon import render_app_icon
from secret_holder.ui.icon_provider import IconProvider
from secret_holder.ui.theme import MIDNIGHT

ICONSET_SIZES = (16, 32, 128, 256, 512)


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render the Secret Holder app icon into a macOS .iconset directory.")
    parser.add_argument("iconset", type=Path, help="target directory, must end with .iconset")
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    application = QGuiApplication(sys.argv[:1])
    icons = IconProvider()
    arguments.iconset.mkdir(parents=True, exist_ok=True)
    for size in ICONSET_SIZES:
        for scale in (1, 2):
            pixel_size = size * scale
            image = render_app_icon(pixel_size, icons, MIDNIGHT)
            suffix = "" if scale == 1 else "@2x"
            target_path = arguments.iconset / f"icon_{size}x{size}{suffix}.png"
            image.save(str(target_path))
    application.quit()
    return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
