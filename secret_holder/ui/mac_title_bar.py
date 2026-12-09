from PySide6.QtWidgets import QWidget


def hide_native_title(widget: QWidget) -> bool:
    try:
        import objc
        from AppKit import NSWindowTitleHidden
    except ImportError:
        return False
    view_address = int(widget.winId())
    native_view = objc.objc_object(c_void_p=view_address)
    native_window = native_view.window()
    if native_window is None:
        return False
    native_window.setTitleVisibility_(NSWindowTitleHidden)
    return True
