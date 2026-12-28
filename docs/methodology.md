# What the numbers mean

A turn is a normalized assistant usage record that an adapter can measure, not a user prompt or necessarily an entire conversation turn. Skipped, unmetered or unavailable records are **not** estimated from prompt length. Counts describe the logs found, not all activity on an account. Project and session identifiers in raw files stay local; the top five sessions are reported only as ranked labels.

## Calendar and rankings

- Calendar year, hours, days and streaks are **UTC**, not the computer’s current time zone. A session with activity on both sides of New Year contributes only its in-year turns; its duration is the elapsed time between the first and last measured in-year turns, not time actively coding.
- Month bars count tokens; heatmap cells count turns (Monday first). Busiest day = most turns, then most tokens, then earliest date. Peak hour = most turns, earliest hour on ties. Neither means that an empty log contains activity at midnight.
- Night owl = percentage of turns in 22:00–04:59 UTC; early bird = percentage in 05:00–09:59 UTC. Daytime turns count toward neither. These are usage patterns, not personal productivity scores.
- Ranked harnesses and models are ordered by token volume, then name. Top sessions are ranked by tokens, not cost. The spend driver is the largest **covered model** by estimated USD. With no known prices, the label explicitly switches to token volume instead.

## Tokens, caching and API-equivalent costs

Fresh input, cache reads, cache writes and output are disjoint. Total = their sum. Cache hit rate is **token-weighted**: reads / (fresh input + reads + writes). The grade is descriptive: A ≥80%, B ≥60%, C ≥40%, D ≥20%, E below 20%, N/A without input. A low grade isn't proof of waste: a session full of novel tasks may have little cacheable context.

The [editable rates](../src/pricing/rates.blood) are a **2026-12-28 snapshot** of standard text API list prices in USD per million tokens. They are **not a bill or savings guarantee**. Applying this snapshot to older events does not reconstruct historical pricing. No purchase, API lookup, organization billing or subscription information is used. Prices exclude tools, audio/image modality premiums, data residency, batch discounts, subscriptions, cache storage/retention fees and tax. Context thresholds, where listed in the table, are determined **per normalized record**, not on yearly totals; some harnesses group several model calls into one record. When the exact retention is missing, use the shortest-priced Anthropic write (5 minutes) or OpenAI write (30 minutes). For models without a separately listed write rate, use the base input rate as a proxy. Dated aliases use the base model estimate. Unknown IDs remain unpriced; a mixed estimate covers **priced tokens only**. No covered data yields null, not zero.

- Estimated cost = sum of each bucket × its model's per-token rate.
- Net estimated cache savings = cached reads × (input rate − read rate) − cache writes × (write rate − input rate). This can be negative if writes cost more than the hits saved.
- Manage rates in one source file. Match model IDs exactly, or a recognized provider/date variant; never prefix-match a higher-priced model to a cheaper relative.

### Primary pricing references

- [Anthropic standard models and cache TTLs](https://platform.claude.com/docs/en/about-claude/pricing)
- [OpenAI standard short/long rates](https://developers.openai.com/api/docs/pricing?latest-pricing=standard&latest-pricing-expanded=true) and legacy model profiles ([GPT-5-Codex](https://developers.openai.com/api/docs/models/gpt-5-codex), [GPT-5.2-Codex](https://developers.openai.com/api/docs/models/gpt-5.2-codex), [GPT-5.3-Codex](https://developers.openai.com/api/docs/models/gpt-5.3-codex), [GPT-4.1](https://developers.openai.com/api/docs/models/gpt-4.1), [GPT-4o](https://developers.openai.com/api/docs/models/gpt-4o))
- [Google Gemini Developer API](https://ai.google.dev/gemini-api/docs/pricing) (3.8 Flash uses the promotional price valid through December 2026; older aliases with changed routing may remain unpriced)
- [Grok standard API rates](https://docs.grok.com/developers/pricing)

## SQLite source integrity

OpenCode and Cursor SQLite scans require a local Python 3 interpreter with SQLite JSON functions. The scanner queries named tables and accounting fields only. It does not open the source database through a writable SQLite connection.

- A stable archive without uncheckpointed writes is queried read-only with SQLite's immutable flag. This avoids creating new `-shm` or `-wal` files next to a closed WAL-mode database.
- When a nonempty `-wal` exists, the scanner copies the database **and its WAL** (which may contain recent turns not yet in the main file) into a private temporary directory. These copies can contain the whole database, not just the fields selected by the query. Source identity, size and modification/change times are checked before and after. Accounting output is released only for a stable snapshot. The directory is created mode 0700, files mode 0600; the scanner cleans it up after the subprocess returns or times out.
- Changing inputs, nonempty rollback journals, insufficient temporary disk space, and live snapshots over 2 GiB or the 30-second subprocess budget can be skipped rather than risking a partial total. If the scan summary looks short, close the source app and rerun, or point `--path` at a consistent local export. No token totals are reconstructed from message text.
