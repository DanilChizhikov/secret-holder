# Secret Holder

macOS app for keeping access tokens and frequently used links at hand. Every entry is copied to the clipboard with one click: from the window or from the menu bar icon.

- Secret values live in the macOS Keychain (service `secret-holder`). Titles, tags and links are stored in `~/Library/Application Support/SecretHolder/entries.json`.
- Copied secrets are marked as concealed, so clipboard managers do not keep them.
- Search, tag filters, optional expiry date with a warning badge.
- Each secret can list where it is used (GitHub repositories, sites, apps) and the name it has there. The Graph screen shows all these dependencies at once, so before rotating a token you can see every place to update.
- Export and import of all entries into a password-encrypted `.shbackup` file (scrypt + AES-256-GCM).
- The storage layer is built around the `Vault` protocol, so a remote server backend can be added next to the local Keychain one.

## Requirements

- macOS, [uv](https://docs.astral.sh/uv/)
- Python 3.13 is installed by uv automatically

## Run from source

```sh
uv sync
uv run python -m secret_holder
```

`SECRET_HOLDER_DATA_DIR` and `SECRET_HOLDER_KEYCHAIN_SERVICE` override the data folder and the Keychain service name, useful for trying the app without touching real data.

## Tests

```sh
uv run pytest
```

## Build the app

```sh
scripts/build_app.sh --install
```

The design mockup is in `design/mockup.html`.
