from secret_holder.services.entry_copier import EntryCopier
from tests.fakes import (
    InMemorySecretStore,
    RecordingClipboardWriter,
    make_link,
    make_secret,
    make_vault,
)


def test_copies_secret_as_concealed_and_link_as_plain_text(tmp_path):
    vault = make_vault(tmp_path, InMemorySecretStore())
    secret = make_secret()
    link = make_link()
    vault.save(secret, "ghp_value")
    vault.save(link)
    clipboard_writer = RecordingClipboardWriter()
    copier = EntryCopier(vault, clipboard_writer)

    copied_secret = copier.copy("gh")
    copier.copy("pulls")

    assert copied_secret.title == "GitHub"
    assert clipboard_writer.writes == [("ghp_value", True), ("https://github.com/pulls", False)]
