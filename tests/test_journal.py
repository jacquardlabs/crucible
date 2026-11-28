#!/usr/bin/env python3
"""Unit tests for scripts/journal.py. Self-running: prints OK."""
import json
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import journal  # noqa: E402 — sys.path must be set first


def _raises(fn, fragment):
    try:
        fn()
    except ValueError as exc:
        assert fragment in str(exc), f"expected {fragment!r} in {exc}"
        return
    raise AssertionError(f"expected ValueError containing {fragment!r}")


def test_append_then_read_round_trips_with_a_timestamp():
    with tempfile.TemporaryDirectory() as d:
        journal.append(d, {"event": "dispatch", "repo": "o/r", "item": "#1", "kind": "bug"})
        records = list(journal.read(d))
        assert len(records) == 1
        assert records[0]["kind"] == "bug"
        assert records[0]["ts"].endswith("Z")


def test_append_creates_the_directory():
    with tempfile.TemporaryDirectory() as d:
        nested = Path(d) / "a" / "b"
        journal.append(str(nested), {"event": "stop", "repo": "o/r", "item": "#1"})
        assert journal.journal_path(str(nested)).is_file()


def test_missing_fields_and_unknown_events_are_rejected():
    with tempfile.TemporaryDirectory() as d:
        _raises(lambda: journal.append(d, {"event": "dispatch", "repo": "o/r"}), "missing item")
        _raises(lambda: journal.append(d, {"event": "nap", "repo": "o/r", "item": "#1"}), "unknown event")
        assert list(journal.read(d)) == []


def test_counted_fields_become_numbers_and_identifiers_stay_strings():
    fields = journal.parse_fields(["raised=4", "lines=12", "round_cap_hit=true", "stage=build", "card=004213987650"])
    assert fields == {"raised": 4, "lines": 12, "round_cap_hit": True, "stage": "build", "card": "004213987650"}
    _raises(lambda: journal.parse_fields(["novalue"]), "key=value")
    _raises(lambda: journal.parse_fields(["raised=four"]), "must be a number")
    _raises(lambda: journal.parse_fields(["round_cap_hit=yes"]), "true or false")


def test_fields_cannot_overwrite_the_flags():
    for key in ("event", "repo", "item", "ts"):
        _raises(lambda key=key: journal.parse_fields([f"{key}=x"]), "set by its own flag")


def test_a_caller_supplied_ts_is_kept():
    with tempfile.TemporaryDirectory() as d:
        journal.append(d, {"event": "pr", "repo": "o/r", "item": " #1 ", "ts": "2026-01-01T00:00:00Z"})
        record = next(journal.read(d))
        assert record["ts"] == "2026-01-01T00:00:00Z"
        assert record["item"] == "#1"


def test_cli_bad_field_exits_2_and_writes_nothing():
    import contextlib
    import io

    with tempfile.TemporaryDirectory() as d:
        with contextlib.redirect_stderr(io.StringIO()):
            code = journal.main(["add", "--dir", d, "--event", "pr", "--repo", "o/r", "--item", "#3", "--field", "novalue"])
        assert code == 2
        assert list(journal.read(d)) == []


def test_a_torn_line_is_skipped_not_fatal():
    with tempfile.TemporaryDirectory() as d:
        journal.append(d, {"event": "dispatch", "repo": "o/r", "item": "#1"})
        with journal.journal_path(d).open("a") as handle:
            handle.write('{"event": "stop", "re')
        assert len(list(journal.read(d))) == 1


def test_cli_add_prints_the_record():
    import contextlib
    import io

    with tempfile.TemporaryDirectory() as d:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = journal.main(["add", "--dir", d, "--event", "pr", "--repo", "o/r", "--item", "#3", "--field", "lines=120"])
        assert code == 0
        assert json.loads(out.getvalue())["lines"] == 120


def test_reading_a_missing_journal_is_empty():
    with tempfile.TemporaryDirectory() as d:
        assert list(journal.read(str(Path(d) / "none"))) == []


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
    print("OK")
