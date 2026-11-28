"""Check this skill's metadata and local documentation integrity, not agent behavior."""

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml


NAME = "codex-backend-engineering-discipline"
ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "SKILL.md", "README.md", "agents/openai.yaml", "LICENSE",
    "references/quality-gates.md", "references/delivery.md",
    "references/reliable-results.md", "tests/scenarios.md",
)


def check(root: Path) -> list[str]:
    errors = []
    for relative in REQUIRED:
        if not (root / relative).is_file():
            errors.append(f"Missing file: {relative}")
    if errors:
        return errors

    try:
        skill = (root / "SKILL.md").read_text(encoding="utf-8")
        match = re.match(r"\A---\n(.*?)\n---\n", skill, re.S)
        if not match:
            raise ValueError("SKILL.md must start with YAML frontmatter")
        metadata = yaml.safe_load(match[1])
        if not isinstance(metadata, dict) or metadata.get("name") != NAME:
            raise ValueError("Invalid skill name")
        description = metadata.get("description")
        if not isinstance(description, str) or not description.strip() or len(description) > 1024:
            raise ValueError("Description must be a nonempty string of at most 1024 characters")
        config = yaml.safe_load((root / "agents/openai.yaml").read_text(encoding="utf-8"))
        interface = config["interface"]
        for key in ("display_name", "short_description", "default_prompt"):
            if not isinstance(interface[key], str) or not interface[key].strip():
                raise ValueError(f"Invalid interface field: {key}")
        if not 25 <= len(interface["short_description"]) <= 64:
            raise ValueError("short_description must contain 25–64 characters")
        if f"${NAME}" not in interface["default_prompt"]:
            raise ValueError("default_prompt must mention the skill")
    except (yaml.YAMLError, ValueError, KeyError, TypeError) as error:
        errors.append(f"Metadata: {error}")

    for path in sorted(root.rglob("*.md")):
        if any(part.startswith(".") for part in path.relative_to(root).parts):
            continue
        fence = None
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            marker = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
            if marker:
                token, suffix = marker.groups()
                if fence is None:
                    fence = token
                elif token[0] == fence[0] and len(token) >= len(fence) and not suffix.strip():
                    fence = None
                continue
            if fence is not None:
                continue
            for target in re.findall(r"\[[^\]]*\]\(([^\s)]+)\)", line):
                url = urlsplit(target)
                if url.scheme or url.netloc or not url.path:
                    continue
                destination = (path.parent / unquote(url.path)).resolve()
                if not destination.is_relative_to(root.resolve()) or not destination.exists():
                    errors.append(f"{path.relative_to(root)}:{number}: Invalid local link: {target}")
        if fence is not None:
            errors.append(f"{path.relative_to(root)}: Unclosed code fence")
    return errors


if __name__ == "__main__":
    problems = check(ROOT)
    print("\n".join(problems) if problems else "Skill metadata and local documentation checks passed.")
    sys.exit(bool(problems))
