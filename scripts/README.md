# Scripts

### build_app.sh

Builds `dist/Secret Holder.app` with PyInstaller: renders the app icon, bundles icons and the theme, ad-hoc signs the bundle.

```sh
scripts/build_app.sh            # build into dist/
scripts/build_app.sh --install  # build and copy into /Applications
scripts/build_app.sh -h         # help
```

### render_app_icon.py

Renders the app icon into a macOS `.iconset` directory. Called by `build_app.sh`; run it directly only to preview the icon.

```sh
uv run python scripts/render_app_icon.py build/AppIcon.iconset
uv run python scripts/render_app_icon.py -h
```
