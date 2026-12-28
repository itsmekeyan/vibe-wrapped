# Contributing

Contributions to new harnesses, format fixes, metric quality and accessible report design are welcome. Keep the CLI local-first and use synthetic fixtures only. Never commit copied personal logs, raw prompts, credentials, repository paths or personal reports.

## Build and verify

Use Blood 0.0.26 (pinned in `package.blood`) and Clang 16+ on a supported platform. See [the install steps](README.md#install). Read the upstream [Blood skill](https://github.com/anomalyco/blood/blob/v0.0.26/skills/blood/SKILL.md) and [guides](https://github.com/anomalyco/blood/tree/v0.0.26/docs/guide) before modifying Blood code.

```sh
blood check
blood test
blood lint
python3 scripts/embed_template.py --check
blood build -o agent-wrapped
python3 tests/check_sqlite.py ./agent-wrapped
./agent-wrapped --root tests/fixtures --year 2026 --no-llm --out demo.html --force
```

Use `blood test src/adapters/YOUR_ADAPTER.blood` for a narrower test loop. Unit tests belong in sibling `*_tests.blood` files. The synthetic SQLite fixtures are reproducible through `python3 tests/fixtures/sqlite/build.py EMPTY_DIRECTORY`; no generated database needs to be committed.

For browser verification, install Playwright in an isolated Python environment (development-only):

```sh
python3 -m venv /tmp/wrapped-browser-test
. /tmp/wrapped-browser-test/bin/activate
pip install playwright
playwright install chromium
python tests/test_report.py demo.html
```

When changing the report, edit `src/render/template.html`, regenerate `src/render/template.blood` with `python3 scripts/embed_template.py`, then rebuild. Test all seven slides, navigation, both PNG sizes, empty data, long model names and an injected string containing HTML/script syntax. Treat every string from a log or narrator as untrusted text; never create HTML from it or fetch third-party assets.

## Add a harness adapter

1. Locate the log schema and default paths in that harness's documentation/source. Record the version or source reference, especially if formats differ.
2. Add a module in `src/adapters/<name>.blood` under `wrapped.adapters.<name>`. Match the existing `scan(root: str) -> wrapped.ScanResult` interface. Declare the filesystem/process effects you use under `needs`, with no unnecessary capabilities.
3. Emit a `wrapped.UsageEvent` per metered assistant record. Timestamps are Unix seconds, fresh input is disjoint from cache reads/writes, and output includes reasoning where the source specifies separately billed reasoning. Some usage records are cumulative or duplicate streamed snapshots; normalize those using their real identifiers or deltas rather than summing repeated counters. Filter by calendar year only after normalization.
4. Use the shared local alias/model filters and discovery helpers in `src/core/common.blood`. Never export raw paths/IDs or prompt content. Read only candidate session files; don't follow symlinks. For SQLite, query the known schema and project only usage fields in read-only mode. Don't run shell-assembled commands. Report skipped/unavailable data, and leave unknown tokens unknown.
5. Register the harness with the CLI and its default path discovery; keep `--path` and `--root` effective. Update the optional narrator's harness allowlist, supported harness documentation, and scan reporting to match.
6. Add tiny realistic synthetic fixtures and deterministic tests for the normal case, duplicates or revisions, malformed/incomplete logs, missing root and unsupported schemas. Use `std.sys.MemFs` and test process providers where applicable; never use real user logs.
7. Run the verification commands above plus the public CLI against the synthetic root. Confirm no private sentinel data appears in any export.

Don't use Blood's unaudited crypto or TLS APIs. The optional local CLI process is the only narration/network entry point; the default scan remains offline.

## Prices

Use primary provider pricing and an explicit snapshot date. Edit `src/pricing/rates.blood` and update [the methodology](docs/methodology.md) with the source and assumptions. Unknown prices must not silently become zero or inherit another model's price by prefix. Preserve disjoint token accounting, context thresholds and the distinction between API-equivalent cost and real billing.
