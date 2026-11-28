#!/usr/bin/env python3
"""Validate .claude-plugin/plugin.json against the required manifest shape.

Also checks every skill: frontmatter `name` matches its directory, a description
exists, and every `${CLAUDE_PLUGIN_ROOT}/...` path a skill names is shipped. A
skill pointing at a script that is not there fails at the worst moment: mid-run,
in a worker nobody is watching. Standard library only, 3.9-compatible.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import List

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / ".claude-plugin" / "plugin.json"
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
NAME = re.compile(r"^[a-z0-9-]+$")
REQUIRED = (
    "name",
    "description",
    "version",
    "author",
    "repository",
    "license",
    "keywords",
)


def validate(data: dict) -> List[str]:
    errors: List[str] = [f"missing required field: {key}" for key in REQUIRED if key not in data]

    name = data.get("name")
    if "name" in data and not isinstance(name, str):
        errors.append("name must be a string")
    elif isinstance(name, str) and not NAME.match(name):
        errors.append(f"name {name!r} must match ^[a-z0-9-]+$")

    version = data.get("version")
    if "version" in data and not isinstance(version, str):
        errors.append("version must be a string")
    elif isinstance(version, str) and not SEMVER.match(version):
        errors.append(f"version {version!r} is not semver (X.Y.Z)")

    author = data.get("author")
    if isinstance(author, dict):
        if "name" not in author:
            errors.append("author.name is required")
    elif "author" in data:
        errors.append("author must be an object with a name")

    if "keywords" in data and not isinstance(data.get("keywords"), list):
        errors.append("keywords must be an array")

    if "license" in data and not (REPO / "LICENSE").is_file():
        errors.append("manifest declares a license but the repo ships no LICENSE file")

    deps = data.get("dependencies")
    if deps is not None and not (isinstance(deps, list) and all(isinstance(d, str) and d for d in deps)):
        errors.append("dependencies must be an array of plugin names")

    return errors


FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
PLUGIN_PATH = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9_./-]+)")


def frontmatter(text: str) -> dict:
    match = FRONTMATTER.match(text)
    if not match:
        return {}
    fields = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            fields[key.strip()] = value.strip()
    return fields


def validate_skills(root: Path) -> List[str]:
    errors: List[str] = []
    skills = sorted((root / "skills").glob("*/SKILL.md"))
    if not skills:
        errors.append("no skills/*/SKILL.md found")
    for skill in skills:
        rel = skill.relative_to(root)
        text = skill.read_text(encoding="utf-8")
        fields = frontmatter(text)
        if not fields:
            errors.append(f"{rel}: missing frontmatter")
            continue
        if fields.get("name") != skill.parent.name:
            errors.append(f"{rel}: name {fields.get('name')!r} must match directory {skill.parent.name!r}")
        if not fields.get("description"):
            errors.append(f"{rel}: description is required")
        errors.extend(
            f"{rel}: names ${{CLAUDE_PLUGIN_ROOT}}/{path}, which is not shipped"
            for path in PLUGIN_PATH.findall(text)
            if not (root / path.rstrip(".")).exists()
        )
    return errors


def main() -> int:
    try:
        data = json.loads(PLUGIN.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"plugin.json could not be read/parsed: {exc}")
        return 1
    errors = validate(data) + validate_skills(REPO)
    if errors:
        print("Plugin manifest validation FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1
    skills = len(list((REPO / "skills").glob("*/SKILL.md")))
    print(f"Plugin manifest valid: {data['name']} v{data['version']}, {skills} skills.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
