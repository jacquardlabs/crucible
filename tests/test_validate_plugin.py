#!/usr/bin/env python3
"""Unit tests for scripts/validate_plugin.py. Self-running: prints OK."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import validate_plugin  # noqa: E402 — sys.path must be set first


def _manifest():
    return {
        "name": "crucible",
        "description": "A delivery flow.",
        "version": "0.1.0",
        "author": {"name": "Jacquard Labs"},
        "repository": "https://github.com/jacquardlabs/crucible",
        "license": "MIT",
        "keywords": ["workflow"],
    }


def _has(errors, fragment):
    assert any(fragment in e for e in errors), f"expected {fragment!r} in {errors}"


def test_the_real_manifest_is_valid():
    data = json.loads((REPO / ".claude-plugin/plugin.json").read_text())
    assert validate_plugin.validate(data) == []


def test_every_required_field_is_reported_when_missing():
    for key in validate_plugin.REQUIRED:
        data = _manifest()
        del data[key]
        _has(validate_plugin.validate(data), f"missing required field: {key}")


def test_bad_version_and_name_are_rejected():
    data = _manifest()
    data["version"] = "1.0"
    _has(validate_plugin.validate(data), "not semver")
    data = _manifest()
    data["name"] = "Exorcist!"
    _has(validate_plugin.validate(data), "must match")


def test_author_needs_a_name():
    data = _manifest()
    data["author"] = {}
    _has(validate_plugin.validate(data), "author.name")


def test_dependencies_must_be_names():
    data = _manifest()
    data["dependencies"] = ["gauntlet", ""]
    _has(validate_plugin.validate(data), "dependencies")
    data["dependencies"] = ["gauntlet", "exorcist"]
    assert validate_plugin.validate(data) == []


def _skill_tree(tmp, name, body):
    (tmp / "skills" / name).mkdir(parents=True)
    (tmp / "skills" / name / "SKILL.md").write_text(body)


def test_the_real_skills_are_valid():
    assert validate_plugin.validate_skills(REPO) == []


def test_skill_name_must_match_directory_and_have_a_description():
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        _skill_tree(tmp, "inbox", "---\nname: outbox\n---\nbody\n")
        errors = validate_plugin.validate_skills(tmp)
        _has(errors, "must match directory")
        _has(errors, "description is required")


def test_skill_naming_a_missing_script_fails():
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "scripts").mkdir()
        (tmp / "scripts" / "card.py").write_text("")
        _skill_tree(
            tmp,
            "work",
            "---\nname: work\ndescription: x\n---\n"
            "run ${CLAUDE_PLUGIN_ROOT}/scripts/card.py and ${CLAUDE_PLUGIN_ROOT}/scripts/gone.py.\n",
        )
        errors = validate_plugin.validate_skills(tmp)
        assert len(errors) == 1, errors
        _has(errors, "scripts/gone.py")


def test_keywords_must_be_a_list():
    data = _manifest()
    data["keywords"] = "workflow"
    _has(validate_plugin.validate(data), "keywords must be an array")


def test_missing_frontmatter_and_no_skills_are_reported():
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "skills").mkdir()
        _has(validate_plugin.validate_skills(tmp), "no skills")
        _skill_tree(tmp, "bare", "just a body\n")
        _has(validate_plugin.validate_skills(tmp), "missing frontmatter")


def test_a_path_ending_a_sentence_still_resolves():
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "scripts").mkdir()
        (tmp / "scripts" / "card.py").write_text("")
        _skill_tree(tmp, "work", "---\nname: work\ndescription: x\n---\nRun ${CLAUDE_PLUGIN_ROOT}/scripts/card.py.\n")
        assert validate_plugin.validate_skills(tmp) == []


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
    print("OK")
