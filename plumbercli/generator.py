import os
from pathlib import Path
from .models import Project, Agent


def generate_project(project: Project, base_path: Path) -> Path:
    """Generate the full project folder structure."""
    project_dir = base_path / project.slug()
    project_dir.mkdir(parents=True, exist_ok=True)

    # ── Directory structure ──────────────────────────────────────────────────
    dirs = [
        project_dir / ".github" / "agents",
        project_dir / ".github" / "skills",
        project_dir / ".github" / "knowledge",
        project_dir / "artifact",
        project_dir / "input",
        project_dir / "dependencies",
        project_dir / "rag",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

    # ── .gitkeep files ───────────────────────────────────────────────────────
    gitkeep_dirs = [
        project_dir / ".github" / "knowledge",
        project_dir / "artifact",
        project_dir / "dependencies",
        project_dir / "input",
        project_dir / "rag",
    ]
    for d in gitkeep_dirs:
        (d / ".gitkeep").touch()

    # ── .gitignore ───────────────────────────────────────────────────────────
    gitignore_content = (
        "# PlumberCLI - generated .gitignore\n"
        "artifact/\n"
        "input/\n"
        ".venv/\n"
        ".vscode/\n"
        "__pycache__/\n"
        "*.pyc\n"
        "*.pyo\n"
        ".DS_Store\n"
        "Thumbs.db\n"
    )
    (project_dir / ".gitignore").write_text(gitignore_content, encoding="utf-8")

    # ── Master agent (index 0) ───────────────────────────────────────────────
    master = Agent(
        name=project.name,
        description=project.description,
        tools=["agent"],
        is_master=True,
    )
    master_path = project_dir / ".github" / "agents" / "0-master.agent.md"
    master_path.write_text(master.to_markdown(), encoding="utf-8")

    # ── Sub-agents ───────────────────────────────────────────────────────────
    for idx, agent in enumerate(project.agents, start=1):
        filename = f"{idx}-{agent.slug()}.agent.md"
        agent_path = project_dir / ".github" / "agents" / filename
        agent_path.write_text(agent.to_markdown(), encoding="utf-8")

    # ── Skills ───────────────────────────────────────────────────────────────
    for skill in project.skills:
        skill_dir = project_dir / ".github" / "skills" / skill.slug()
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / "SKILL.md").write_text(skill.to_markdown(), encoding="utf-8")

    return project_dir
