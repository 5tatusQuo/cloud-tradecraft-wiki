# LLM Tradecraft Wiki

An LLM-maintained Markdown wiki for Microsoft 365 and Azure attack tradecraft.

The project ingests security research, incident reports, whitepapers, and tool
documentation; normalizes each source; assigns deterministic revision IDs; and
compiles traceable wiki pages with citations back to source revisions.

## Goals

- Keep tradecraft knowledge in plain Markdown files that improve over time.
- Preserve provenance for claims, detections, KQL queries, and tool commands.
- Detect stale pages when new source revisions or high-value candidates appear.
- Support automated source discovery without automatically trusting search results.
- Compile concise pages from structured evidence cards with a quality gate.

## Repository Layout

- `config/wiki.yaml`: wiki taxonomy, compile settings, and validation rules.
- `config/discovery.yaml`: Tavily discovery queries, allowlists, and scoring rules.
- `config/discovery.local.yaml`: local Tavily API key override, ignored by Git.
- `sources/registry.yaml`: approved canonical sources.
- `sources/candidates.yaml`: discovered sources awaiting review.
- `data/normalized/`: generated normalized source revisions, ignored by Git.
- `data/index/`: generated topic, source, and stale-page indexes, ignored by Git.
- `wiki/`: Markdown wiki output.
- `src/tradewiki/`: pipeline implementation.
- `prompts/`: versioned prompt templates.

## Quickstart

Install the package in editable mode:

```powershell
py -m pip install -e ".[dev]"
```

Run the full local pipeline:

```powershell
tradewiki refresh
```

If the `tradewiki` console command is not available in your shell, use:

```powershell
$env:PYTHONPATH = "src"
py -m tradewiki.cli refresh
```

## Tavily API Key

Copy the example local config and add your key:

```powershell
Copy-Item config/discovery.local.example.yaml config/discovery.local.yaml
```

Then edit `config/discovery.local.yaml`:

```yaml
providers:
  tavily:
    api_key: tvly-your-key-here
```

`config/discovery.local.yaml` is ignored by Git. If `api_key` is not set there,
the discovery command falls back to the `api_key_env` value in
`config/discovery.yaml`, which defaults to `TAVILY_API_KEY`.

Run discovery:

```powershell
tradewiki discover
```

Discovery writes reviewable results to `sources/candidates.yaml`. It does not
automatically trust or compile new sources.

## Source Workflow

1. Add a manual source or run discovery to populate `sources/candidates.yaml`.
2. Review and promote useful candidates into `sources/registry.yaml`.
3. Run `python -m tradewiki.cli refresh` to ingest, index, compile, and validate.

The canonical wiki compiles only from promoted source revisions. Candidate
sources can still flag pages as possibly stale so reviewers know where new
material may matter.

Promote a candidate:

```powershell
tradewiki promote cand-example123 --trust-tier secondary
```

Then refresh:

```powershell
tradewiki refresh
```

## Wiki Compilation

Approved source revisions are first reduced into structured evidence cards, then
compiled into concise wiki pages. A quality-review pass removes obvious fluff,
duplicate claims, uncited generated claims, and incomplete KQL fragments before
validation accepts the page.

By default, `config/wiki.yaml` uses the deterministic `dry-run` provider so tests
and CI do not need an API key. To enable the LLM-backed editor, set
`compile.provider` to `openai-compatible`, set `compile.model`, and provide an
API key through `compile.api_key_env`.

Example `config/wiki.yaml` compile settings:

```yaml
compile:
  provider: openai-compatible
  model: gpt-4.1-mini
  api_key_env: OPENAI_API_KEY
  base_url: https://api.openai.com/v1
```

Use strict validation for generated pages:

```powershell
tradewiki validate --strict
```

## Commands

```powershell
tradewiki discover              # Search Tavily and update source candidates
tradewiki promote <candidate>   # Promote a candidate into the approved registry
tradewiki ingest                # Fetch approved sources and create normalized revisions
tradewiki index                 # Build source and topic indexes
tradewiki stale                 # Write staleness report
tradewiki compile <page>        # Compile one wiki page
tradewiki compile-all           # Compile all sourced wiki pages
tradewiki validate --strict     # Validate citations and generated-page quality
tradewiki refresh               # Ingest, index, stale-check, compile, and validate
```

## Generated Data

`data/normalized/` and `data/index/` are generated and ignored by Git. Recreate
them with:

```powershell
tradewiki refresh
```

If a page references a revision but compile cannot find the normalized artifact,
run:

```powershell
tradewiki ingest
tradewiki compile-all
```

## Troubleshooting

If `python` is not found on Windows, use the Python launcher:

```powershell
py -m pip install -e ".[dev]"
py -m pytest
```

If `tradewiki` is not found after installation, run through the module path:

```powershell
$env:PYTHONPATH = "src"
py -m tradewiki.cli refresh
```

If Tavily discovery fails with a missing key, create
`config/discovery.local.yaml` from `config/discovery.local.example.yaml` and add
`providers.tavily.api_key`.

If LLM synthesis fails with a missing key, either keep `compile.provider:
dry-run` in `config/wiki.yaml` or set the environment variable named by
`compile.api_key_env`.

If strict validation fails, inspect the reported page and source revision, then
rerun:

```powershell
tradewiki refresh
```
