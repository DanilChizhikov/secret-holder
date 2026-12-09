from dataclasses import asdict, dataclass
from pathlib import Path
from string import Template

STYLESHEET_TEMPLATE_PATH = Path(__file__).with_name("theme.qss")


@dataclass(frozen=True)
class ThemeColors:
    sidebar: str
    window: str
    raised: str
    raised_hover: str
    field: str
    dialog: str
    toast: str
    line: str
    line_strong: str
    hover: str
    active: str
    text: str
    text_secondary: str
    muted: str
    faint: str
    dim: str
    accent: str
    accent_hover: str
    accent_ink: str
    accent_text: str
    accent_soft: str
    accent_line: str
    neutral_soft: str
    neutral_line: str
    neutral_icon: str
    ok: str
    amber: str
    amber_soft: str
    red: str
    red_soft: str
    danger: str
    danger_ink: str
    switch_off: str
    knob: str


MIDNIGHT = ThemeColors(
    sidebar="#131923",
    window="#0e131b",
    raised="#1c2430",
    raised_hover="#232d3b",
    field="#0a0e14",
    dialog="#161d28",
    toast="#222b39",
    line="#10b4c8ff",
    line_strong="#1eb4c8ff",
    hover="#0ab4c8ff",
    active="#14b4c8ff",
    text="#e8edf4",
    text_secondary="#c0c8d4",
    muted="#8f9aab",
    faint="#748093",
    dim="#556073",
    accent="#6f9cf5",
    accent_hover="#86adf8",
    accent_ink="#0a1222",
    accent_text="#9bbcff",
    accent_soft="#1a6f9cf5",
    accent_line="#386f9cf5",
    neutral_soft="#08b4c8ff",
    neutral_line="#14b4c8ff",
    neutral_icon="#a3aec0",
    ok="#5fd39a",
    amber="#f0b45a",
    amber_soft="#1af0b45a",
    red="#ff8a80",
    red_soft="#1aff8a80",
    danger="#d9483e",
    danger_ink="#ffffff",
    switch_off="#2f3949",
    knob="#ffffff",
)


def build_stylesheet(colors: ThemeColors) -> str:
    template_text = STYLESHEET_TEMPLATE_PATH.read_text(encoding="utf-8")
    template = Template(template_text)
    color_values = asdict(colors)
    return template.substitute(color_values)
