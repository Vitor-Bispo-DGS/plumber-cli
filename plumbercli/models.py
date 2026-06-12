from dataclasses import dataclass, field
from typing import List

AVAILABLE_TOOLS = [
    "agent",
    "browser",
    "edit",
    "execute",
    "read",
    "search",
    "todo",
    "vscode",
    "web",
]


@dataclass
class Agent:
    name: str
    description: str
    tools: List[str] = field(default_factory=list)
    is_master: bool = False

    def to_markdown(self) -> str:
        tools_str = ", ".join(self.tools) if self.tools else ""
        user_invocable = "true" if self.is_master else "false"
        return (
            f"---\n"
            f"name: {self.name}\n"
            f"description: {self.description}\n"
            f"tools: {tools_str}\n"
            f"user-invocable: {user_invocable}\n"
            f"---\n"
        )

    def slug(self) -> str:
        return _slugify(self.name)


@dataclass
class Skill:
    name: str
    description: str

    def to_markdown(self) -> str:
        return (
            f"---\n"
            f"name: {self.name}\n"
            f"description: {self.description}\n"
            f"---\n"
        )

    def slug(self) -> str:
        return _slugify(self.name)


@dataclass
class Project:
    name: str
    description: str
    agents: List[Agent] = field(default_factory=list)
    skills: List[Skill] = field(default_factory=list)

    def slug(self) -> str:
        return _slugify(self.name)


def _slugify(text: str) -> str:
    """Convert text to lowercase slug with hyphens, removing accents and special chars."""
    import unicodedata
    import re

    # Normalize and remove accents
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    # Lowercase
    text = text.lower()
    # Replace spaces and underscores with hyphens
    text = re.sub(r"[\s_]+", "-", text)
    # Remove non-alphanumeric except hyphens
    text = re.sub(r"[^a-z0-9\-]", "", text)
    # Collapse multiple hyphens
    text = re.sub(r"-+", "-", text)
    # Strip leading/trailing hyphens
    text = text.strip("-")
    return text
