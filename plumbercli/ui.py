from rich.console import Console
from rich.theme import Theme
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich import box

# ── Theme ────────────────────────────────────────────────────────────────────
THEME = Theme(
    {
        "primary": "bold #00D4FF",
        "secondary": "#7B61FF",
        "accent": "bold #FF6B6B",
        "success": "bold #00FF9D",
        "warning": "bold #FFD93D",
        "muted": "#888888",
        "dim_text": "dim #AAAAAA",
        "title": "bold #00D4FF",
        "subtitle": "#7B61FF",
        "border": "#333366",
        "highlight": "bold #FFFFFF on #7B61FF",
        "selected": "bold #00FF9D",
        "unselected": "#AAAAAA",
        "agent_color": "#00D4FF",
        "skill_color": "#FF6B6B",
        "header_bg": "#0A0A1A",
        "key": "bold #FFD93D",
    }
)

console = Console(theme=THEME)

# ── ASCII Art ────────────────────────────────────────────────────────────────
LOGO = r"""
 ██████╗ ██╗     ██╗   ██╗███╗   ███╗██████╗ ███████╗██████╗      ██████╗██╗     ██╗
 ██╔══██╗██║     ██║   ██║████╗ ████║██╔══██╗██╔════╝██╔══██╗    ██╔════╝██║     ██║
 ██████╔╝██║     ██║   ██║██╔████╔██║██████╔╝█████╗  ██████╔╝    ██║     ██║     ██║
 ██╔═══╝ ██║     ██║   ██║██║╚██╔╝██║██╔══██╗██╔══╝  ██╔══██╗    ██║     ██║     ██║
 ██║     ███████╗╚██████╔╝██║ ╚═╝ ██║██████╔╝███████╗██║  ██║    ╚██████╗███████╗██║
 ╚═╝     ╚══════╝ ╚═════╝ ╚═╝     ╚═╝╚═════╝ ╚══════╝╚═╝  ╚═╝     ╚═════╝╚══════╝╚═╝
"""

MINI_LOGO = "◆ PlumberCLI"


def print_logo():
    console.print(
        Align.center(
            Text(LOGO, style="primary"),
        )
    )
    console.print(
        Align.center(
            Text(
                "Pipeline AI Agent Project Initializer  ·  v1.0.0",
                style="subtitle",
            )
        )
    )
    console.print()


def header_panel(title: str, subtitle: str = "") -> Panel:
    content = Text()
    content.append("◆ PlumberCLI  ", style="primary")
    content.append("│  ", style="muted")
    content.append(title, style="title")
    if subtitle:
        content.append("  ·  ", style="muted")
        content.append(subtitle, style="subtitle")
    return Panel(
        Align.center(content),
        box=box.HEAVY,
        border_style="border",
        padding=(0, 2),
    )


def divider(label: str = ""):
    if label:
        console.rule(f"[muted]{label}[/]", style="border")
    else:
        console.rule(style="border")


def prompt_style(text: str) -> str:
    return f"[primary]❯[/] [bold]{text}[/]"


def key_hint(key: str, action: str) -> str:
    return f"[key]{key}[/] [dim_text]{action}[/]"
