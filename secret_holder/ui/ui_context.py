from dataclasses import dataclass

from secret_holder.ui.icon_provider import IconProvider
from secret_holder.ui.theme import ThemeColors


@dataclass(frozen=True)
class UiContext:
    icons: IconProvider
    colors: ThemeColors
