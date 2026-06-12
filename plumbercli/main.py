"""
PlumberCLI — Pipeline AI Agent Project Initializer
Entry point: `plumber` command
"""
import typer
from rich.console import Console

app = typer.Typer(
    name="plumber",
    help="PlumberCLI — Inicializador de projetos de agentes de IA em pipeline.",
    add_completion=False,
    rich_markup_mode="rich",
    no_args_is_help=False,
)

console = Console()


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """
    PlumberCLI — Pipeline AI Agent Project Initializer.

    Execute sem argumentos para iniciar a interface interativa.
    """
    if ctx.invoked_subcommand is None:
        from .flows import run_app
        run_app()


@app.command("new")
def cmd_new():
    """Inicia o fluxo guiado de criação de um novo projeto."""
    from .flows import run_app
    run_app()


@app.command("help")
def cmd_help():
    """Exibe a ajuda sobre o framework e o PlumberCLI."""
    from .flows import show_help
    show_help()


@app.command("version")
def cmd_version():
    """Exibe a versão do PlumberCLI."""
    from . import __version__
    console.print(f"[bold]PlumberCLI[/] v{__version__}")


def cli():
    """Wrapper for setuptools entry_point."""
    app()


if __name__ == "__main__":
    cli()
