#!/usr/bin/env python3
"""Unit tests for scripts/card.py. Self-running: prints OK."""
import contextlib
import io
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import card  # noqa: E402 — sys.path must be set first
import journal  # noqa: E402


def _render(**overrides):
    args = {
        "stop": "review",
        "repo": "o/r",
        "item": "#12",
        "route": "deliverable",
        "stage": "build",
        "did": "Opened PR #40 with the parity matrix all green",
        "recommend": "Merge; two declined findings are style-only",
        "action": "Review PR #40, starting at src/auth/",
        "next_step": "done",
        "link": "https://example.test/pr/40",
    }
    args.update(overrides)
    return card.render(**args)


def test_render_carries_every_field_and_a_parsable_marker():
    text, marker = _render()
    for fragment in ("Review", "Opened PR #40", "Merge;", "Review PR #40", "https://example.test/pr/40", "done"):
        assert fragment in text, fragment
    assert card.parse(text) == marker
    assert marker["stop"] == "review" and marker["next"] == "done"


def test_parse_returns_the_last_card_in_a_thread():
    first, _ = _render(stage="acceptance", stop="approve", next_step="build")
    second, marker = _render()
    thread = first + "\nhuman: looks good\n" + second
    assert card.parse(thread)["card"] == marker["card"]
    assert card.parse("no cards here") is None


def _rejects(overrides, fragment):
    try:
        _render(**overrides)
    except ValueError as exc:
        assert fragment in str(exc)
        return
    raise AssertionError(fragment)


def test_unknown_stop_and_empty_action_are_rejected():
    _rejects({"stop": "nap"}, "unknown stop")
    _rejects({"action": "  "}, "--action")


def test_cli_render_journals_the_stop_and_writes_the_card():
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "scratch" / "card.md"
        argv = [
            "render", "--dir", d, "--out", str(out), "--stop", "decide", "--repo", "o/r",
            "--item", "#7", "--route", "question", "--stage", "spike", "--did", "Wrote the trade study",
            "--recommend", "Queue", "--action", "Pick queue or stream", "--next", "done",
        ]
        with contextlib.redirect_stdout(io.StringIO()):
            assert card.main(argv) == 0
        marker = card.parse(out.read_text())
        stops = [r for r in journal.read(d) if r["event"] == "stop"]
        assert len(stops) == 1
        assert stops[0]["card"] == marker["card"]
        assert stops[0]["stop"] == "decide"


def test_cli_rejected_card_journals_nothing():
    with tempfile.TemporaryDirectory() as d:
        argv = [
            "render", "--dir", d, "--stop", "act", "--repo", "o/r", "--item", "#7",
            "--route", "bug", "--stage", "fix", "--did", " ", "--action", "x", "--next", "fix",
        ]
        with contextlib.redirect_stderr(io.StringIO()):
            assert card.main(argv) == 2
        assert list(journal.read(d)) == []


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
    print("OK")
