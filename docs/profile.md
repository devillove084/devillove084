# Maintain the dynamic profile

The introduction, selected projects, technical interests, and contact links are edited in the README. Three marked regions show an engineering focus map, active projects, and a dashboard for recent activity and languages used. Extending the topic vocabulary or adding reviewed summaries to the evidence report requires editing `profile.toml`. Each reviewed summary is bound to a specific public pull request.

## Run locally

Install Python 3.11 or newer, [uv](https://docs.astral.sh/uv/), and [GitHub CLI](https://cli.github.com/). Run from the profile repository root.

```sh
gh auth status
uv run profile collect
uv run profile analyze
uv run profile render --dry-run
uv run profile update
uv run profile update --offline --region CURRENT_FOCUS --dry-run
uv run profile check --online
uv run --extra preview profile preview --theme dark
uv run python -m unittest discover -s tests -v
```

`update` collects, analyzes, validates, and renders in sequence. `--offline` uses the last successful snapshot. `--dry-run` prints a unified diff and may refresh ignored caches. Repeat `--region` to update a subset. Preview writes `.profile-cache/preview.html`. Open it in a browser and use `--theme light`, `dark`, or `auto` to inspect the themes.

For public API access the collector uses `GH_TOKEN`, `GITHUB_TOKEN`, or the existing `gh` session, in that order. `--anonymous` uses public REST within GitHub’s much smaller quota. A local proxy that rate-limits GitHub can be bypassed for the API with `NO_PROXY=api.github.com` if the host can reach GitHub directly. All caches and evidence snapshots live under the ignored `.profile-cache/` directory.

## Evidence and scoring

1. **Collect.** REST Search discovers authored public PRs, issues, and default-branch commit candidates. A separate search covers recent merges of older PRs. GraphQL paginates review contributions and supplies public commit-repository corroboration. REST enumerates individual submitted reviews, release authors, and changed files. Owned repository metadata supplies discovery. It carries zero score by itself. Public Events discovers release candidates and GitHub currently caps its timeline at 300 entries across 30 days. [GitHub Events documentation](https://docs.github.com/en/rest/activity/events)
2. **Normalize.** Verify public repository visibility before using artifacts. Deduplicate by canonical URL and commit SHA, prefer upstream over fork copies, and remove known merge and constituent SHAs already scored as merged PRs. Exclude the Profile repository, merge and automated housekeeping commits, and unlinked authors. Cache paginated REST responses with TTLs and conditional requests. Split date queries over the 1,000-result search ceiling and fail clearly if collection stays incomplete or requests exceed the bounded retry budget. [GitHub Search documentation](https://docs.github.com/en/rest/search/search)
3. **Analyze.** PRs start at 8 points when merged, 4 when open, or 1.5 when closed. Implementation, tests, build, and docs multiply the base by 1, 0.75, 0.55, and 0.15. Verified implementation, test, and build commits start at 1.5 before the multiplier. Releases contribute up to 3, reviews up to 0.9 and issues 0.45. Scores halve every 75 days. Per-kind caps within each 30-day age band control volume. Supported technical topics, reviewed historical implementation, and a small human-configured priority can influence rankings. Fork scores are discounted. Stars, watches, forks, and `updated_at` are absent from the score.
4. **Render.** The report explains scores and evidence in 30-, 90-, and 365-day windows and an older-work inventory. Currently Active requires substantive public changes or qualifying releases in the last 90 days. Core Projects can persist through quiet periods. Selected Open Source Contributions requires a verified merged upstream changeset. Historical Projects and Exploring retain older work and prototypes without promoting them to the activity list. The chart measures distinct repositories with sampled implementation, testing, or build work alongside substantial merged PRs. SVGs use local assets and GitHub’s documented `picture` theme selection. [GitHub profile rendering documentation](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github)

The commit sample covers up to four candidate diffs per repository per calendar month in the rolling year. Older owned projects get a small authored default-branch check. The historical PR and issue search starts in 2021. Release discovery covers recently pushed original repositories owned by the profile and public release events. GitHub Search cannot account for all off-default-branch work, activity in inaccessible repositories, or unlinked commit authors. PRs are dated by their merge date when merged and their creation date otherwise. The dashboard ranks the four most frequent identified languages in sampled source and test diffs. An individual file can be counted in multiple changesets, and C/C++ headers with an ambiguous extension are excluded from the visual ranking.

## Use local Codex

```sh
codex login status
uv run profile update --writer codex --dry-run
uv run profile update --offline --writer codex
```

The local writer was built against Codex CLI 0.172.0. It calls `codex exec` using the existing login, a temporary directory, a read-only sandbox, structured output, and disabled shell and web-search tools. Verify flags for other releases with `codex exec --help`. [OpenAI documentation for non-interactive Codex](https://learn.chatgpt.com/docs/non-interactive-mode)

The writer receives a shortlist of topic IDs, their approved labels, and the public projects behind them. GitHub titles, descriptions, commit messages, repository README text, patches, and credentials stay outside the prompt. Codex or an API provider may choose which topics the map emphasizes and in what order. The map connects each selected topic to up to two recent public projects. The structured analysis retains the underlying evidence URLs and reviewed PR summaries. A hidden memo reuses a custom selection while its input fingerprint matches, including on deterministic runs.

## GitHub Actions

The scheduled run starts each Monday at 03:23 UTC. **Run workflow** also supports producing a patch without creating a PR. The default refresh renders from the triggering default-branch revision and proposes a PR only when a managed README section or SVG changes. It uses a content-addressed branch so retrying an identical patch reuses the same PR. Publication checks the base SHA and leaves a downloadable patch if the base advances or publication fails.

The collection job has a read-only token. The publication job requests `contents: write` and `pull-requests: write`. Under **Settings → Actions → General → Workflow permissions**, the repository must allow GitHub Actions to create and approve pull requests for the built-in token. This workflow creates PRs. The base branch remains subject to its normal review and merge rules. [GitHub Actions permission settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository)

To opt in to the API writer, set the Actions secrets `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL`. The base is the HTTPS API root ending in `/v1` for a typical Chat Completions-compatible provider. The provider must accept JSON object mode. Missing settings, API failure, or rejected model choices fall back to deterministic output. PR checks run the deterministic path. A local ChatGPT login is used only by local Codex.

See [initial audit](research.md) for upstream projects reviewed and contribution evidence behind the first profile.
