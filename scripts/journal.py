#!/usr/bin/env python3
"""Append-only flow journal: one JSON object per line, outside every repo.

The journal is how crucible's flow diagnoses itself. Scripts write it, not the
model's memory: card.py journals every stop it renders, and the skills call
`journal.py add` at each dispatch, stage boundary, review, and outcome.

Events carry identifiers and numbers only, never code or document text.

    journal.py add --dir DIR --event stage_start --repo owner/name --item '#12' \
        --field stage=build --field route=deliverable
    journal.py path --dir DIR

Standard library only, 3.9-compatible.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Union

FILENAME = "journal.jsonl"
EVENTS = (
    "dispatch",
    "stage_start",
    "stage_end",
    "stop",
    "act",
    "review",
    "pr",
    "split",
    "hold",
    "outcome",
)
REQUIRED = ("event", "repo", "item")
# Only these fields are counted, so only these become numbers or booleans.
# Everything else (card ids, stages, refs) stays a string: an all-digit card id
# coerced to an int would never join back to its stop.
NUMERIC = ("raised", "verified", "fixed", "declined", "round", "lines", "number", "waiting")
BOOLEAN = ("round_cap_hit",)


def journal_path(data_dir: str) -> Path:
    return Path(data_dir).expanduser() / FILENAME


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def coerce(key: str, value: str) -> Union[int, float, bool, str]:
    """Counted fields become numbers so retro can sum them; every other field is a string."""
    if key in NUMERIC:
        if re.fullmatch(r"-?\d+", value):
            return int(value)
        if re.fullmatch(r"-?\d+\.\d+", value):
            return float(value)
        raise ValueError(f"field {key} must be a number, got {value!r}")
    if key in BOOLEAN:
        if value not in ("true", "false"):
            raise ValueError(f"field {key} must be true or false, got {value!r}")
        return value == "true"
    return value


def parse_fields(pairs: Optional[List[str]]) -> Dict[str, object]:
    fields: Dict[str, object] = {}
    for pair in pairs or []:
        key, sep, value = pair.partition("=")
        if not sep or not key:
            raise ValueError(f"field {pair!r} is not key=value")
        if key in (*REQUIRED, "ts"):
            raise ValueError(f"field {key} is set by its own flag, not --field")
        fields[key] = coerce(key, value.strip())
    return fields


def validate(event: dict) -> List[str]:
    errors = [f"missing {key}" for key in REQUIRED if not event.get(key)]
    if event.get("event") and event["event"] not in EVENTS:
        errors.append(f"unknown event {event['event']!r}; expected one of {', '.join(EVENTS)}")
    return errors


def append(data_dir: str, event: dict) -> dict:
    errors = validate(event)
    if errors:
        raise ValueError("; ".join(errors))
    record = {"ts": event.get("ts") or now(), **{k: v for k, v in event.items() if k != "ts"}}
    record["item"] = str(record["item"]).strip()
    path = journal_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")
    return record


def read(data_dir: str) -> Iterator[dict]:
    """Every well-formed record, oldest first. A torn last line is skipped, not fatal."""
    path = journal_path(data_dir)
    if not path.is_file():
        return
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(record, dict):
                yield record


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="append one event")
    add.add_argument("--dir", required=True, help="data directory, normally ${CLAUDE_PLUGIN_DATA}")
    add.add_argument("--event", required=True, choices=EVENTS)
    add.add_argument("--repo", required=True)
    add.add_argument("--item", required=True)
    add.add_argument("--field", action="append", help="key=value, repeatable")

    where = sub.add_parser("path", help="print the journal file path")
    where.add_argument("--dir", required=True)

    args = parser.parse_args(argv)
    if args.command == "path":
        print(journal_path(args.dir))
        return 0
    try:
        fields = parse_fields(args.field)
        record = append(args.dir, {"event": args.event, "repo": args.repo, "item": args.item, **fields})
    except ValueError as exc:
        print(f"journal: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(record, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
