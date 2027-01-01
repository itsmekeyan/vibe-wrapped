# Vibe Wrapped

**A year of coding with agents, in one offline report.**

Vibe Wrapped turns local coding-agent usage logs into seven interactive slides: tokens and model mix, cache efficiency, API-equivalent cost, rhythms and streaks, heavy sessions, a playful archetype, and a ready-to-share PNG.

No service to sign up for. No telemetry. No dashboard account. The CLI, `agent-wrapped`, is written in [Blood](https://github.com/anomalyco/blood). The report is a single HTML file with its charts, styles, scripts and share card built in.

## Preview

![Cover slide from synthetic demo data](docs/assets/cover.png)

![Share card from synthetic demo data](docs/assets/share-card.png)

*Example screenshots from synthetic fixtures, not a personal account.*

## Install

Requires Git, Blood **0.0.26**, and Clang **16+** on macOS 15+ (Apple Silicon) or Linux (x86-64-v3 or ARM64 where the upstream release supports it). Native builds also need the usual C toolchain and system linker. See [Blood's release](https://github.com/anomalyco/blood/releases/tag/v0.0.26) for supported binaries.

If Blood is not installed, download and inspect its pinned official installer before running it:

```sh
curl -fsSLo blood-install.sh https://raw.githubusercontent.com/anomalyco/blood/v0.0.26/tools/install/install.sh
less blood-install.sh
sh blood-install.sh --version 0.0.26
export PATH="$HOME/.blood/bin:$PATH"
blood --version
clang --version
```

Build from this repository:

```sh
git clone https://github.com/itsmekeyan/vibe-wrapped.git
cd vibe-wrapped
blood check
blood test
blood build -o agent-wrapped
./agent-wrapped --help
```

Optional: place that binary in a directory on your PATH. Python 3 with its standard-library `sqlite3` module enables OpenCode and Cursor SQLite parsing; JSON/JSONL scanners work without Python. The SQLite branches need JSON1 support in that Python SQLite build (normally provided by current Python versions). No additional runtime dependencies are needed for the HTML report.

## Your Wrapped

```sh
./agent-wrapped --year 2026 --no-llm --open
./agent-wrapped --year 2026 --out my-2026.html --json my-2026.json --no-llm
```

The default year is the current UTC calendar year (use `--year` to choose another). Without `--no-llm`, an interactive run may offer optional narration through a locally installed Claude or Codex CLI; choose Skip for deterministic copy. Noninteractive runs do not contact a provider. There are no account prerequisites for stats-only mode. Claude runs in [bare mode](https://code.claude.com/docs/en/headless#start-faster-with-bare-mode), which excludes subscription OAuth and requires `ANTHROPIC_API_KEY` or supported provider credentials. A subscription-only Claude installation may fall back to local copy. Codex runs in ephemeral, read-only mode using its local authentication.

| Option | Meaning |
| --- | --- |
| `--year YYYY` | Select UTC calendar year (1970–9999). |
| `--out FILE.html` | Output location; default `agent-wrapped-YYYY.html`. |
| `--json [FILE.json]` | Also emit the anonymous aggregate summary. Omit the filename for JSON on stdout. |
| `--open` | Open the local HTML file in the browser. |
| `--no-llm` | Skip narration entirely. |
| `--root DIR` | Scan only named harness subdirectories of this root, ignoring automatic discovery and environment overrides. |
| `--path NAME=DIR` | Override one harness root. Repeat for different names. |
| `--force` | Explicitly overwrite existing report/JSON output. |
| `--help`, `--version` | Show help and version. |

### Try without reading your own logs

The committed fixtures are entirely synthetic:

```sh
./agent-wrapped --root tests/fixtures --year 2026 --no-llm \
  --out demo.html --json demo.json --open
```

To also exercise the SQLite branches, create a fresh synthetic root and overlay the JSON fixtures:

```sh
fixture_root=$(mktemp -d)
python3 tests/fixtures/sqlite/build.py "$fixture_root"
cp -R tests/fixtures/claude tests/fixtures/codex tests/fixtures/opencode \
  tests/fixtures/pi tests/fixtures/omp tests/fixtures/cursor_grok \
  tests/fixtures/gemini "$fixture_root/"
./agent-wrapped --root "$fixture_root" --year 2026 --no-llm \
  --out demo-with-sqlite.html --json demo-with-sqlite.json --open
```

For a richer synthetic year resembling the previews above, generate a larger fixture set in a new subdirectory:

```sh
demo_root="$(mktemp -d)/logs"
python3 scripts/make_demo.py "$demo_root"
./agent-wrapped --root "$demo_root" --year 2026 --no-llm --out demo-rich.html --open
```

No coding-agent account, historic logs or provider calls are needed for these examples. To run the SQLite golden/privacy test, use `python3 tests/check_sqlite.py ./agent-wrapped`.

## Supported harnesses

The scanner discovers local roots rather than contacting a vendor. Override names and paths with `--path`; equivalent environment variables are `AGENT_WRAPPED_<NAME>_PATH` (upper-case, e.g. `AGENT_WRAPPED_CODEX_PATH`). Explicit paths take precedence, then `--root`, then environment overrides, then automatic discovery.

| Harness / override name | Default roots and supported records |
| --- | --- |
| Claude Code / `claude` | `~/.claude/projects` (`$CLAUDE_CONFIG_DIR/projects` if set); assistant JSONL with usage. |
| Codex CLI / `codex` | `~/.codex/sessions` or `$CODEX_HOME/sessions`; per-response usage records and legacy cumulative counters. |
| OpenCode / `opencode` | `$XDG_DATA_HOME/opencode` or `~/.local/share/opencode`; message JSON and supported SQLite message schemas. |
| Pi / `pi` | `~/.pi/agent/sessions` or `$PI_CODING_AGENT_DIR/sessions`; metered assistant JSONL. |
| Oh My Pi / `omp` | `~/.omp/agent/sessions` or `$OMP_CODING_AGENT_DIR/sessions`; metered assistant JSONL. Set an explicit override for older layouts. Don't scan the same Pi sessions twice. |
| Cursor / `cursor` (or `cursor_grok` group) | Linux: `$XDG_CONFIG_HOME/Cursor/User` or `~/.config/Cursor/User`; macOS: `~/Library/Application Support/Cursor/User`. Reads metered assistant rows in supported `globalStorage` / `workspaceStorage` databases. |
| Grok Build / `grok` (or `cursor_grok` group) | `~/.grok/sessions`, `~/.grok/agent-host/sessions`; per-turn `usage.json` ledgers. |
| Gemini CLI / `gemini` | `~/.gemini/tmp`; recorded Gemini message usage in JSONL and legacy JSON chat logs. |

For custom locations:

```sh
./agent-wrapped --path codex=/path/to/sessions --path claude=/path/to/projects --no-llm
```

Different versions, user settings and retention policies may record different data. Cursor in particular can contain conversation history without trustworthy token counts. Vibe Wrapped does not fabricate usage from conversation text, and some sessions may be absent entirely. Missing roots, unsupported schemas, failed SQLite reads and malformed records are handled on a best-effort basis; inspect each harness's scan summary rather than assuming zero means no historical activity. This is a local log snapshot, not an authoritative vendor invoice or account export.

## Share it

Open the generated HTML in a modern browser. Navigate with the arrow keys, the on-screen controls, or touch navigation. On the final slide, choose **Landscape 1200 × 675** or **Square 1080 × 1080**, then **Download PNG**. Post the resulting image to X, LinkedIn, or your preferred platform; you can copy the caption or use the device's native sharing sheet where supported. Estimated API value is excluded from the share card by default; explicitly check the option to include it.

The full report includes more detail than the PNG. Review before sharing it.

## Privacy and accuracy

- Parsing and aggregation are local, with no automatic upload. The report has no remote fonts, analytics, scripts or other external dependencies.
- The scanner reads supported log files; SQLite parsing uses a read-only local Python process that selects accounting fields. No prompt or code content is included in the output. No full project paths or raw session identifiers are exported.
- Optional narration is opt-in. Only a compact projection of aggregate counts, timing patterns and filtered model/harness labels is passed into the selected local CLI, not full logs, individual sessions, prompts or code. That CLI may use its provider's network and account, incur usage charges and be subject to its privacy terms. A failed narration request falls back to stats-only copy.
- Token categories are disjoint; time patterns use UTC. API-equivalent dollar values are estimates from a pinned, editable price list, not actual spend, and unknown models stay unpriced. A partial estimate covers priced tokens only. Net cache savings can be negative.

See [calculation methodology and price sources](docs/methodology.md) for definitions, assumptions and caveats.

## Contribute

`src/adapters` holds the harness-specific parsers, `src/analytics` the year-in-review engine, `src/pricing` the editable prices, `src/llm` optional narration, `src/cli` discovery/options, and `src/render` the self-contained report. See [CONTRIBUTING.md](CONTRIBUTING.md) for adding an adapter, fixtures and verification.

[MIT](LICENSE).
