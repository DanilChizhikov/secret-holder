from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from secret_holder.ui.widgets.factory import WidgetFactory


def labeled_field(factory: WidgetFactory, label_text: str, field: QWidget, hint_text: str = "") -> QWidget:
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    label = factory.label(label_text, "fieldLabel")
    layout.addWidget(label)
    layout.addWidget(field)
    if hint_text:
        hint = factory.label(hint_text, "fieldHint", word_wrap=True)
        layout.addWidget(hint)
    return container


def error_label(factory: WidgetFactory) -> QLabel:
    label = factory.label("", "fieldError", word_wrap=True)
    label.hide()
    return label


def show_error(label: QLabel, message: str) -> None:
    label.setText(message)
    label.setVisible(bool(message))
