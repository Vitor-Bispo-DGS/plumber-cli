"""
Interactive TUI flows built with Rich + standard terminal input.
Cross-platform key input: msvcrt on Windows, tty/termios on Unix.
"""
import os
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich.align import Align
from rich.prompt import Prompt, Confirm
from rich import box

from .models import Agent, Skill, Project, AVAILABLE_TOOLS
from .ui import console, header_panel, divider, prompt_style, key_hint, print_logo
from .generator import generate_project


# ── Cross-platform key reading ───────────────────────────────────────────────

if sys.platform == "win32":
    import msvcrt

    def _getch() -> str:
        """Read a single key press on Windows, normalising arrow keys."""
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):          # special / extended key prefix
            ext = msvcrt.getwch()
            mapping = {
                "H": "\x1b[A",  # up
                "P": "\x1b[B",  # down
                "K": "\x1b[D",  # left
                "M": "\x1b[C",  # right
            }
            return mapping.get(ext, "")
        if ch == "\r":
            return "\n"
        return ch

else:
    import tty
    import termios

    def _getch() -> str:
        """Read a single key press on Unix, normalising arrow keys."""
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                ch2 = sys.stdin.read(1)
                ch3 = sys.stdin.read(1)
                return f"\x1b{ch2}{ch3}"
            return ch
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)


def _read_line(prompt_text: str, default: str = "") -> str:
    """Read a line of input with a styled prompt."""
    console.print(prompt_text, end="")
    try:
        value = input(" ").strip()
        return value if value else default
    except (KeyboardInterrupt, EOFError):
        console.print("\n[accent]Cancelado.[/]")
        return default


# ── Multi-select checkbox widget ─────────────────────────────────────────────

def multi_select(options: List[str], title: str, preselected: List[str] = None) -> List[str]:
    """
    Interactive multi-select with arrow keys + space to toggle.
    Returns list of selected option strings.
    """
    selected = set(preselected or [])
    cursor = 0

    def render():
        console.clear()
        console.print(header_panel("Seleção de Ferramentas", title))
        console.print()
        console.print(
            f"  {key_hint('↑↓', 'navegar')}   "
            f"{key_hint('SPACE', 'selecionar/desmarcar')}   "
            f"{key_hint('ENTER', 'confirmar')}   "
            f"{key_hint('A', 'selecionar tudo')}   "
            f"{key_hint('C', 'limpar tudo')}"
        )
        console.print()

        table = Table(
            box=box.SIMPLE,
            show_header=False,
            padding=(0, 2),
            expand=False,
        )
        table.add_column("", width=4)
        table.add_column("Tool", style="bold")
        table.add_column("Info", style="dim_text")

        tool_descriptions = {
            "agent":   "Permite invocar outros agentes",
            "browser": "Automação de navegador web",
            "edit":    "Edição de arquivos no filesystem",
            "execute": "Execução de comandos e scripts",
            "read":    "Leitura de arquivos e diretórios",
            "search":  "Busca no sistema de arquivos",
            "todo":    "Gerenciamento de tarefas",
            "vscode":  "Integração com VS Code",
            "web":     "Requisições HTTP e APIs web",
        }

        for i, opt in enumerate(options):
            is_cursor = i == cursor
            is_sel = opt in selected

            checkbox = "[success]●[/]" if is_sel else "[muted]○[/]"
            name_style = "selected" if is_sel else ("primary" if is_cursor else "unselected")
            prefix = "[primary]▶[/] " if is_cursor else "  "

            table.add_row(
                f"{prefix}{checkbox}",
                Text(opt, style=name_style),
                tool_descriptions.get(opt, ""),
            )

        console.print(Align.center(table))
        console.print()
        if selected:
            sel_text = Text()
            sel_text.append("  Selecionadas: ", style="muted")
            sel_text.append(", ".join(sorted(selected)), style="success")
            console.print(sel_text)

    while True:
        render()
        key = _getch()

        if key in ("\x1b[A", "k"):   # up
            cursor = (cursor - 1) % len(options)
        elif key in ("\x1b[B", "j"): # down
            cursor = (cursor + 1) % len(options)
        elif key == " ":             # toggle
            opt = options[cursor]
            if opt in selected:
                selected.discard(opt)
            else:
                selected.add(opt)
        elif key in ("a", "A"):      # select all
            selected = set(options)
        elif key in ("c", "C"):      # clear
            selected = set()
        elif key in ("\r", "\n"):    # confirm
            break
        elif key in ("q", "\x03"):   # quit / ctrl-c
            raise KeyboardInterrupt

    return [o for o in options if o in selected]


# ── Menu selector ────────────────────────────────────────────────────────────

def menu_select(options: List[Tuple[str, str]], title: str = "", cursor_init: int = 0) -> int:
    """
    Navigate a list of (label, description) pairs with arrow keys.
    Returns the index of the chosen option.
    """
    cursor = cursor_init

    def render():
        if title:
            console.print(f"\n  [subtitle]{title}[/]\n")
        for i, (label, desc) in enumerate(options):
            if i == cursor:
                console.print(f"  [primary]▶[/] [highlight] {label} [/]  [dim_text]{desc}[/]")
            else:
                console.print(f"    [unselected]{label}[/]  [dim_text]{desc}[/]")
        console.print()
        console.print(
            f"  {key_hint('↑↓', 'navegar')}   {key_hint('ENTER', 'selecionar')}"
        )

    while True:
        console.clear()
        render()
        key = _getch()

        if key in ("\x1b[A", "k"):
            cursor = (cursor - 1) % len(options)
        elif key in ("\x1b[B", "j"):
            cursor = (cursor + 1) % len(options)
        elif key in ("\r", "\n"):
            return cursor
        elif key in ("\x03", "q"):
            raise KeyboardInterrupt


# ── Project Dashboard ────────────────────────────────────────────────────────

def _render_dashboard(project: Project, status_msg: str = ""):
    """Render the main project creation dashboard."""
    console.clear()
    console.print(header_panel("Criação de Projeto", project.name))
    console.print()

    # Two columns: agents (left) | skills (right)
    agents_table = Table(
        title="[agent_color]◈ Agentes[/]",
        box=box.SIMPLE_HEAD,
        border_style="border",
        header_style="agent_color",
        show_lines=False,
        expand=True,
        min_width=36,
    )
    agents_table.add_column("#", style="muted", width=3)
    agents_table.add_column("Nome", style="bold")
    agents_table.add_column("Tools", style="dim_text")

    # Master agent always first
    agents_table.add_row("0", f"[primary]mestre[/] [muted](master)[/]", "agent")
    for i, agent in enumerate(project.agents, 1):
        tools_str = ", ".join(agent.tools[:3])
        if len(agent.tools) > 3:
            tools_str += f" +{len(agent.tools)-3}"
        agents_table.add_row(str(i), agent.name, tools_str or "[muted]—[/]")

    skills_table = Table(
        title="[skill_color]◈ Skills[/]",
        box=box.SIMPLE_HEAD,
        border_style="border",
        header_style="skill_color",
        show_lines=False,
        expand=True,
        min_width=36,
    )
    skills_table.add_column("#", style="muted", width=3)
    skills_table.add_column("Nome", style="bold")
    skills_table.add_column("Descrição", style="dim_text")

    if project.skills:
        for i, skill in enumerate(project.skills, 1):
            desc = skill.description[:30] + "…" if len(skill.description) > 30 else skill.description
            skills_table.add_row(str(i), skill.name, desc)
    else:
        skills_table.add_row("—", "[muted]Nenhuma skill ainda[/]", "")

    console.print(Columns([agents_table, skills_table], equal=True, expand=True))
    console.print()

    if status_msg:
        console.print(f"  [success]✓ {status_msg}[/]")
        console.print()

    # Footer menu
    footer_options = [
        ("N", "ovo agente"),
        ("S", "kill nova"),
        ("R", "eordenar agentes"),
        ("C", "oncluir e gerar"),
        ("?", "Ajuda"),
        ("Q", "uitar"),
    ]
    footer = Text()
    footer.append("  ")
    for key, label in footer_options:
        footer.append(f"[{key}]", style="key")
        footer.append(label + "   ", style="dim_text")
    console.print(footer)
    console.print()


def run_dashboard(project: Project, status_msg: str = "") -> str:
    """
    Show the dashboard and return the user's choice:
    'agent', 'skill', 'reorder', 'finish', 'help', 'quit'
    """
    key_map = {
        "n": "agent", "N": "agent",
        "s": "skill", "S": "skill",
        "r": "reorder", "R": "reorder",
        "c": "finish", "C": "finish",
        "?": "help",
        "q": "quit", "Q": "quit",
        "\x03": "quit",
    }
    while True:
        _render_dashboard(project, status_msg)
        status_msg = ""
        key = _getch()
        if key in key_map:
            return key_map[key]


# ── New Agent Flow ───────────────────────────────────────────────────────────

def flow_new_agent() -> Optional[Agent]:
    console.clear()
    console.print(header_panel("Novo Agente", ""))
    console.print()

    name = ""
    while not name:
        name = _read_line(prompt_style("Nome do agente:"))
        if not name:
            console.print("  [accent]Nome é obrigatório.[/]")

    description = ""
    while not description:
        description = _read_line(prompt_style("Descrição do agente:"))
        if not description:
            console.print("  [accent]Descrição é obrigatória.[/]")

    console.print()
    tools = multi_select(AVAILABLE_TOOLS, f"Ferramentas para: {name}")

    console.clear()
    console.print(header_panel("Novo Agente", "Resumo"))
    console.print()

    summary = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    summary.add_column("Campo", style="muted")
    summary.add_column("Valor", style="bold")
    summary.add_row("Nome", f"[agent_color]{name}[/]")
    summary.add_row("Descrição", description)
    summary.add_row("Tools", ", ".join(tools) if tools else "[muted]nenhuma[/]")
    console.print(summary)
    console.print()

    console.print(f"  {key_hint('ENTER', 'confirmar')}   {key_hint('C', 'cancelar')}")
    key = _getch()
    if key in ("c", "C", "\x03"):
        return None

    return Agent(name=name, description=description, tools=tools)


# ── New Skill Flow ───────────────────────────────────────────────────────────

def flow_new_skill() -> Optional[Skill]:
    console.clear()
    console.print(header_panel("Nova Skill", ""))
    console.print()

    name = ""
    while not name:
        name = _read_line(prompt_style("Nome da skill:"))
        if not name:
            console.print("  [accent]Nome é obrigatório.[/]")

    description = ""
    while not description:
        description = _read_line(prompt_style("Descrição da skill:"))
        if not description:
            console.print("  [accent]Descrição é obrigatória.[/]")

    console.clear()
    console.print(header_panel("Nova Skill", "Resumo"))
    console.print()

    summary = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    summary.add_column("Campo", style="muted")
    summary.add_column("Valor", style="bold")
    summary.add_row("Nome", f"[skill_color]{name}[/]")
    summary.add_row("Descrição", description)
    console.print(summary)
    console.print()

    console.print(f"  {key_hint('ENTER', 'confirmar')}   {key_hint('C', 'cancelar')}")
    key = _getch()
    if key in ("c", "C", "\x03"):
        return None

    return Skill(name=name, description=description)


# ── Reorder Agents Flow ──────────────────────────────────────────────────────

def flow_reorder_agents(agents: List[Agent]) -> List[Agent]:
    """
    Two-step reorder: pick source agent, then pick target position.
    The source agent is moved to just before the target.
    """
    if len(agents) < 2:
        console.clear()
        console.print(header_panel("Reordenar Agentes", ""))
        console.print()
        console.print("  [muted]Adicione pelo menos 2 agentes para reordenar.[/]")
        console.print()
        console.print(f"  {key_hint('ENTER', 'voltar')}")
        _getch()
        return agents

    agents = list(agents)
    cursor = 0
    selected_idx: Optional[int] = None

    def render(msg: str = ""):
        console.clear()
        console.print(header_panel("Reordenar Agentes", ""))
        console.print()

        if selected_idx is None:
            console.print("  [subtitle]Passo 1:[/] Selecione o agente que deseja mover\n")
        else:
            console.print(
                f"  [subtitle]Passo 2:[/] Mover "
                f"[primary]{agents[selected_idx].name}[/] "
                f"para antes de qual posição?\n"
            )

        for i, agent in enumerate(agents):
            is_cursor = i == cursor
            is_sel = i == selected_idx

            if is_sel:
                icon = "[warning]◉[/]"
                style = "warning"
            elif is_cursor:
                icon = "[primary]▶[/]"
                style = "primary"
            else:
                icon = " "
                style = "unselected"

            order_num = f"[muted]{i+1}.[/]"
            console.print(f"  {icon} {order_num} [{style}]{agent.name}[/]  [dim_text]{agent.description[:40]}[/]")

        console.print()
        if msg:
            console.print(f"  [success]✓ {msg}[/]")
        console.print(
            f"  {key_hint('↑↓', 'navegar')}   "
            f"{key_hint('ENTER', 'selecionar/mover')}   "
            f"{key_hint('ESC', 'cancelar seleção')}   "
            f"{key_hint('Q', 'voltar')}"
        )

    msg = ""
    while True:
        render(msg)
        msg = ""
        key = _getch()

        if key in ("\x1b[A", "k"):
            cursor = (cursor - 1) % len(agents)
        elif key in ("\x1b[B", "j"):
            cursor = (cursor + 1) % len(agents)
        elif key in ("\r", "\n"):
            if selected_idx is None:
                selected_idx = cursor
            else:
                if selected_idx != cursor:
                    agent = agents.pop(selected_idx)
                    new_pos = cursor if cursor < selected_idx else cursor
                    agents.insert(new_pos, agent)
                    msg = f"'{agent.name}' movido para posição {new_pos + 1}"
                selected_idx = None
        elif key == "\x1b":
            selected_idx = None
        elif key in ("q", "Q", "\x03"):
            break

    return agents


# ── Help Screen ──────────────────────────────────────────────────────────────

def show_help():
    console.clear()
    console.print(header_panel("Ajuda", "PlumberCLI"))
    console.print()

    help_content = """
[title]◈ O que é o PlumberCLI?[/]

  PlumberCLI é uma ferramenta de linha de comando para inicializar projetos de
  [primary]agentes de IA em modelo de pipeline[/]. Ele gera automaticamente a estrutura
  de pastas, arquivos de configuração de agentes e skills no padrão reconhecido
  pelo [secondary]VS Code Copilot[/].

[title]◈ Como funciona o framework?[/]

  ● [primary]Agente Mestre[/] — O orquestrador da pipeline. Sempre presente como [muted]0-master.agent.md[/]
  ● [primary]Subagentes[/]   — Executam partes da tarefa, gerando [secondary]artefatos[/] reutilizáveis
  ● [primary]Skills[/]       — Capacidades específicas reutilizadas pelos agentes
  ● [primary]Artefatos[/]    — Saídas dos agentes: textos, mídia, código, documentação

[title]◈ Estrutura gerada[/]

  [muted]meu-projeto/[/]
  [muted]├── .github/[/]
  [muted]│   ├── agents/[/]        [dim_text]← arquivos .agent.md[/]
  [muted]│   ├── skills/[/]        [dim_text]← pastas com SKILL.md[/]
  [muted]│   └── knowledge/[/]     [dim_text]← repositório de conhecimento[/]
  [muted]├── artifact/[/]          [dim_text]← saídas dos agentes[/]
  [muted]├── input/[/]             [dim_text]← dados de entrada[/]
  [muted]├── dependencies/[/]      [dim_text]← dependências externas[/]
  [muted]└── rag/[/]               [dim_text]← base para RAG[/]

[title]◈ Atalhos do dashboard[/]

  [key]N[/] Novo agente    [key]S[/] Nova skill    [key]R[/] Reordenar agentes
  [key]C[/] Concluir       [key]?[/] Ajuda          [key]Q[/] Sair

[title]◈ Uso via CLI[/]

  [muted]plumber[/]       [dim_text]Inicia o fluxo interativo[/]
  [muted]plumber new[/]   [dim_text]Cria um novo projeto[/]
  [muted]plumber help[/]  [dim_text]Exibe esta ajuda[/]
    """

    console.print(help_content)
    console.print()
    console.print(f"  {key_hint('ENTER / Q', 'voltar')}")
    _getch()


# ── New Project Name Flow ────────────────────────────────────────────────────

def flow_new_project() -> Optional[Project]:
    console.clear()
    print_logo()
    divider("Novo Projeto")
    console.print()

    name = ""
    while not name:
        name = _read_line(prompt_style("Nome do projeto:"))
        if not name:
            console.print("  [accent]Nome é obrigatório.[/]")

    description = ""
    while not description:
        description = _read_line(prompt_style("Descrição do projeto:"))
        if not description:
            console.print("  [accent]Descrição é obrigatória.[/]")

    return Project(name=name, description=description)


# ── Finish / Generate ────────────────────────────────────────────────────────

def flow_finish(project: Project) -> bool:
    """Ask for output path and generate the project."""
    console.clear()
    console.print(header_panel("Gerar Projeto", project.name))
    console.print()

    default_path = str(Path.cwd())
    console.print(f"  [muted]Caminho padrão:[/] [dim_text]{default_path}[/]")
    console.print()
    raw_path = _read_line(
        prompt_style("Pasta de destino [dim_text](Enter para usar padrão)[/]:"),
        default=default_path,
    )
    target = Path(raw_path).expanduser().resolve()

    if not target.exists():
        console.print(f"\n  [accent]O caminho [bold]{target}[/] não existe.[/]")
        create_it = _read_line(prompt_style("Criar? (s/n):"), default="s").lower()
        if create_it == "s":
            target.mkdir(parents=True, exist_ok=True)
        else:
            return False

    # Summary
    console.print()
    console.print(
        Panel(
            f"  [muted]Projeto:[/]   [bold]{project.name}[/]\n"
            f"  [muted]Agentes:[/]   [primary]{1 + len(project.agents)}[/] (1 mestre + {len(project.agents)} subagentes)\n"
            f"  [muted]Skills:[/]    [skill_color]{len(project.skills)}[/]\n"
            f"  [muted]Destino:[/]   [dim_text]{target / project.slug()}[/]",
            title="[title]Confirmação[/]",
            border_style="border",
            padding=(1, 2),
        )
    )
    console.print()
    console.print(f"  {key_hint('ENTER', 'gerar projeto')}   {key_hint('C', 'cancelar')}")

    key = _getch()
    if key in ("c", "C", "\x03"):
        return False

    project_dir = generate_project(project, target)

    console.clear()
    console.print(header_panel("Projeto Gerado!", "✓"))
    console.print()
    console.print(
        Panel(
            f"\n  [success]Projeto criado com sucesso![/]\n\n"
            f"  [muted]Localização:[/]\n"
            f"  [primary]{project_dir}[/]\n",
            border_style="success",
            padding=(1, 2),
            box=box.HEAVY,
        )
    )
    console.print()
    console.print(
        f"  [dim_text]Para começar:[/]\n"
        f"  [muted]  cd {project_dir}[/]\n"
    )
    console.print(f"  {key_hint('ENTER', 'voltar ao início')}")
    _getch()
    return True


# ── Main Application Loop ────────────────────────────────────────────────────

def run_app():
    """Main interactive application entry point."""
    while True:
        console.clear()
        print_logo()

        options = [
            ("Novo projeto", "Iniciar criação guiada de um projeto"),
            ("Ajuda",        "Entender o framework e o PlumberCLI"),
            ("Sair",         "Encerrar o programa"),
        ]
        choice = menu_select(options, "O que deseja fazer?")

        if choice == 0:
            project = flow_new_project()
            if project is None:
                continue

            status_msg = "Projeto iniciado! Adicione agentes e skills."
            while True:
                action = run_dashboard(project, status_msg)
                status_msg = ""

                if action == "agent":
                    agent = flow_new_agent()
                    if agent:
                        project.agents.append(agent)
                        status_msg = f"Agente '{agent.name}' adicionado."

                elif action == "skill":
                    skill = flow_new_skill()
                    if skill:
                        project.skills.append(skill)
                        status_msg = f"Skill '{skill.name}' adicionada."

                elif action == "reorder":
                    project.agents = flow_reorder_agents(project.agents)
                    status_msg = "Ordem de agentes atualizada."

                elif action == "help":
                    show_help()

                elif action == "finish":
                    flow_finish(project)
                    break

                elif action == "quit":
                    console.clear()
                    console.print("\n  [muted]Até logo![/]\n")
                    return

        elif choice == 1:
            show_help()

        elif choice == 2:
            console.clear()
            console.print("\n  [muted]Até logo![/]\n")
            break
