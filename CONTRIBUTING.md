# Contributing

## Local checks

```bash
for t in tests/test_*.py; do python3 "$t"; done
python3 scripts/validate_plugin.py
uv run --no-project --with ruff==0.16.0 ruff check scripts tests
uv run --no-project --with vermin==1.8.0 vermin --no-tips -t=3.9- scripts/
```

## Conventions

- **Conventional Commits** for every commit subject. semantic-release reads the
  branch's commits; a non-conforming subject produces no release, not an error.
- **Never edit the version in `.claude-plugin/plugin.json` by hand.** CI bumps it on
  merge to `main`, tags, publishes a release, and pings the marketplace to re-pin.
- **3.9 floor for `scripts/`**, enforced by vermin: they run on whatever `python3` the
  host has. Standard library only.
- **No vendor names in skills.** Skills name capabilities; `reference/bindings.md`
  holds the defaults.
- **Deltas only.** Prompt files state where behavior departs from the model's default.
- **Verifiable gates over adjectives.** A rule is a check someone can run.
- **Scripts journal, the model doesn't remember.** Anything `retro` needs must be
  written by a script call the skill makes, never left to the model to recall.
