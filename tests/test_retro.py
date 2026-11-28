#!/usr/bin/env python3
"""Unit tests for scripts/retro.py. Self-running: prints OK."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import retro  # noqa: E402 — sys.path must be set first

T0 = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)


def _r(event, item="#1", hours=0.0, **fields):
    ts = T0 + timedelta(hours=hours)
    return {"event": event, "repo": "o/r", "item": item, "ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"), **fields}


def _records(raw):
    return retro.select(raw, None, None)


def test_human_wait_pairs_acts_with_their_cards():
    rows = _records([
        _r("stop", hours=0, card="a", stop="review"),
        _r("act", hours=5, card="a", verdict="approve"),
        _r("stop", item="#2", hours=0, card="b", stop="approve"),
        _r("act", item="#2", hours=1, card="b", verdict="changes", stage="acceptance"),
        _r("act", item="#3", hours=1, card="orphan"),
    ])
    wait = retro.human_wait(rows)
    assert wait["review"] == {"n": 1, "median_h": 5.0, "max_h": 5.0}
    assert wait["approve"]["n"] == 1
    assert retro.rework(rows)["sent_back_by_stage"] == {"acceptance": 1}


def test_worker_time_spans_matching_starts_and_ends():
    rows = _records([
        _r("stage_start", hours=0, stage="build"),
        _r("stage_end", hours=2, stage="build"),
        _r("stage_end", item="#9", hours=3, stage="build"),
    ])
    assert retro.worker_time(rows)["build"] == {"n": 1, "median_h": 2.0, "max_h": 2.0}


def test_reviewer_yield_sums_counts_and_shares():
    rows = _records([
        _r("review", lane="all", raised=4, verified=3, fixed=2, declined=1),
        _r("review", lane="all", raised=2, verified=2, fixed=2, declined=0),
    ])
    lane = retro.reviewer_yield(rows)["all"]
    assert lane["runs"] == 2 and lane["raised"] == 6 and lane["fixed"] == 4
    assert lane["fixed_share"] == 0.67 and lane["declined_share"] == 0.17


def test_sizing_counts_prs_per_item_and_split_reasons():
    rows = _records([
        _r("pr", item="#1", lines=400),
        _r("pr", item="#2", lines=100),
        _r("pr", item="#2", lines=50),
        _r("split", item="#5", reason="one-way-door"),
        _r("split", item="#6", reason="none"),
    ])
    size = retro.sizing(rows)
    assert size["prs_per_item"] == {1: 1, 2: 1}
    assert size["pr_lines_median"] == 100
    assert size["split_reasons"] == {"one-way-door": 1, "none": 1}


def test_stalled_flags_old_starts_and_unanswered_stops_only():
    rows = _records([
        _r("stage_start", item="#1", hours=0, stage="build"),
        _r("stop", item="#2", hours=0, card="c", stop="review"),
        _r("stop", item="#3", hours=0, card="d", stop="review"),
        _r("act", item="#3", hours=1, card="d"),
        _r("stage_start", item="#4", hours=95, stage="fix"),
    ])
    now, stale = T0 + timedelta(hours=96), timedelta(days=3)
    assert [s["item"] for s in retro.stalled(rows, now, stale, retro.WORKER_STALL)] == ["#1"]
    assert [s["item"] for s in retro.stalled(rows, now, stale, retro.HUMAN_WAIT)] == ["#2"]


def test_select_filters_repo_and_window_and_drops_bad_records():
    no_event = {k: v for k, v in _r("pr").items() if k != "event"}
    raw = [_r("pr", hours=0), {**_r("pr", hours=48), "repo": "x/y"}, {**_r("pr"), "ts": "garbage"}, no_event]
    assert len(retro.select(raw, "o/r", None)) == 1
    assert len(retro.select(raw, None, T0 + timedelta(hours=1))) == 1


def test_markdown_renders_an_empty_journal():
    data = retro.report([], T0, timedelta(days=3))
    text = retro.markdown(data)
    assert "0 events across 0 items" in text and "- none" in text


def test_outcomes_and_holds_are_counted():
    rows = _records([
        _r("outcome", result="merged"),
        _r("outcome", item="#2", result="merged"),
        _r("outcome", item="#3", result="closed"),
        _r("hold", item="#4", waiting=7),
    ])
    data = retro.report(rows, T0, timedelta(days=3))
    assert data["outcomes"] == {"merged": 2, "closed": 1}
    assert data["holds"] == 1


def test_markdown_renders_populated_sections():
    rows = _records([
        _r("stage_start", item="#1", hours=0, stage="build"),
        _r("stop", item="#2", hours=0, card="c", stop="review"),
        _r("review", item="#3", lane="code-auditor", raised=2, fixed=1, declined=1),
    ])
    text = retro.markdown(retro.report(rows, T0 + timedelta(days=5), timedelta(days=3)))
    assert "o/r #1: stage_start at build" in text
    assert "o/r #2: stop" in text
    assert "code-auditor" in text


def test_cli_json_with_no_window():
    import contextlib
    import io
    import json
    import tempfile

    sys.path.insert(0, str(REPO / "scripts"))
    import journal

    with tempfile.TemporaryDirectory() as d:
        journal.append(d, {"event": "pr", "repo": "o/r", "item": "#1", "ts": "2020-01-01T00:00:00Z"})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert retro.main(["--dir", d, "--json", "--days", "0"]) == 0
        assert json.loads(out.getvalue())["events"] == 1


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
    print("OK")
