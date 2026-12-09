# Scripts

### build_app.sh

Builds `dist/Secret Holder.app` with PyInstaller: checks requirements (uv, Command Line Tools), installs dependencies, renders the app icon, bundles icons and the theme, ad-hoc signs the bundle. Every step prints its number and elapsed time. The first run on a new Mac downloads Python 3.13 and about 150 MB of packages, which takes a few minutes.

```sh
scripts/build_app.sh            # build into dist/
scripts/build_app.sh --install  # build and copy into /Applications
scripts/build_app.sh --verbose  # full PyInstaller log
scripts/build_app.sh -h         # help
```

### render_app_icon.py

Renders the app icon into a macOS `.iconset` directory. Called by `build_app.sh`; run it directly only to preview the icon.

```sh
uv run python scripts/render_app_icon.py build/AppIcon.iconset
uv run python scripts/render_app_icon.py -h
```
