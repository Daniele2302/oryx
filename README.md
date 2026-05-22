# Finance News Pipeline

A Python-first local prototype for collecting finance news from legal RSS/API metadata sources, normalizing articles, optionally enriching them with the OpenAI API, scoring them with a transparent experimental editorial signal, and exporting CSV, JSON, and a simple HTML daily brief.

This prototype is for informational and research purposes only. It does not provide investment advice.

## Project Goal

The goal is to build a small, inspectable finance news pipeline that can run locally on macOS and CPU without a database or local machine-learning models. The main logic lives in `src/`; notebooks are reserved for execution, debugging, and export review.

## Architecture

- `src/connectors/`: legal source connectors for public RSS feeds, GDELT metadata, and SEC EDGAR metadata.
- `src/processing/`: normalization, text cleanup, language filtering, deduplication, ticker/company extraction, and rule-based categorization.
- `src/nlp/`: OpenAI API enrichment for summaries, sentiment, risk flags, and editorial relevance.
- `src/scoring/`: experimental news score calculation.
- `src/output/`: CSV, JSON, and simple HTML exporters.
- `src/utils/`: logging, JSON cache, rate limiting, and hashing helpers.
- `notebooks/`: notebook entry point for local execution/debugging.
- `data/`: local cache and generated output files.
- `logs/`: local pipeline logs.

## Legal And Data-Source Constraints

- Use only legal sources: official APIs, official RSS feeds, public feeds, accessible snippets, licensed providers, or user-provided API keys.
- Do not scrape aggressively.
- Do not bypass paywalls.
- Do not fetch full article text unless it is legally available and short.
- OpenAI enrichment receives only compact metadata: title, source, date, snippet/description, tickers, companies, and topics.
- Do not use Hugging Face, transformers, torch, TensorFlow, or local ML models.
- Do not use SQLite or any local database for now.

## Local Setup On macOS

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run a basic import check:

```bash
PYTHONPATH=. python -c "from src.config import Settings; print(Settings.from_env().project_root)"
```

## `.env` Setup

Create a local `.env` file:

```bash
cp .env.example .env
```

Then edit `.env`:

```text
OPENAI_API_KEY=
OPENAI_MODEL=
MAX_ARTICLES_PER_RUN=40
MAX_OPENAI_ARTICLES_PER_RUN=40
CACHE_ENABLED=true
OUTPUT_DIR=data/output
LOG_LEVEL=INFO
SEC_USER_AGENT=finance-news-pipeline/0.1 your-email@example.com
ENABLED_SOURCES=yahoo_finance,marketwatch,nyt_business,cnbc_markets,techcrunch_startups,imf_news,federal_reserve_news,ecb_newsroom,bis,coindesk_markets,gdelt,sec_edgar
```

`OPENAI_API_KEY` and `OPENAI_MODEL` are required only for OpenAI enrichment. If they are missing, the pipeline skips AI enrichment and still completes.

When OpenAI is not configured, summaries are clearly marked as snippet-based development summaries. They are built only from legal source metadata such as titles and descriptions.

`ENABLED_SOURCES` is a comma-separated list of registered source IDs. The default enabled sources are:

- `yahoo_finance`
- `marketwatch`
- `nyt_business`
- `cnbc_markets`
- `techcrunch_startups`
- `imf_news`
- `federal_reserve_news`
- `ecb_newsroom`
- `bis`
- `coindesk_markets`
- `gdelt`
- `sec_edgar`

Many future sources are registered as disabled placeholders until a legal public feed, official API, licensed API, or user-provided API key is available.

## Run From Terminal

From the project root:

```bash
python -m src.pipeline
```

Logs are written to both the console and:

```text
logs/pipeline.log
```

## Run From Notebook

Open:

```text
notebooks/run_pipeline.ipynb
```

Use the notebook as a thin execution/debug layer. Import and call:

```python
from src.pipeline import run_pipeline

articles = run_pipeline()
```

## Output Files

Each run writes dated outputs to `data/output/`:

```text
articles_YYYY-MM-DD.csv
articles_YYYY-MM-DD.json
daily_brief_YYYY-MM-DD.html
```

The HTML brief groups articles by:

- `TOP PICKS`
- `AI STOCKS`
- `DEALS`
- `ALPHA SCORE`
- `RISK ALERTS`
- `DAILY BRIEF`

## Adding A New Connector

Source registration lives in:

```text
src/connectors/registry.py
```

The pipeline reads enabled source IDs from `ENABLED_SOURCES` and asks the registry to instantiate only implemented connectors. This means most new source work should not require editing `src/pipeline.py`.

To add a new connector:

1. Confirm the source is legal to use for this project: official API, official RSS feed, public feed, licensed provider, or user-provided API key.
2. Do not scrape paywalled pages or bypass access controls.
3. Create a connector module in `src/connectors/`.
4. Subclass `BaseConnector`.
5. Return `list[Article]` from `fetch()`.
6. Normalize only legal metadata/snippets unless full text is explicitly licensed or otherwise legally available.
7. Add a `SourceDefinition` in `src/connectors/registry.py` with `implemented=True` and a factory.
8. Add the source ID to `.env` under `ENABLED_SOURCES`.

Example registry entry:

```python
SourceDefinition(
    source_id="example_source",
    display_name="Example Source",
    enabled_by_default=False,
    implemented=True,
    source_type="rss",
    notes="Official RSS metadata.",
    factory=lambda settings: ExampleSourceConnector(),
)
```

Paid or unavailable sources should stay in the registry with `implemented=False` and should remain disabled until credentials, licensing, and terms of use are clear.

## Quality Checks

Run the lightweight unit tests:

```bash
PYTHONPATH=. python -m unittest discover -s tests
```

Run the pipeline smoke test:

```bash
python -m src.pipeline
```

## Current Limitations

- No database yet.
- RSS/API metadata may not include full text.
- Summaries depend on available snippets.
- Source availability and API limits may change.
- Alpha score is experimental and not predictive.

## Future Improvements

- Add provider-specific configuration for source lists and query terms.
- Add richer tests around connector normalization using saved fixtures.
- Add optional licensed data-provider connectors.
- Add better source health reporting and retry telemetry.
- Add notebook cells for reviewing generated CSV/JSON/HTML outputs.
- Add optional scheduling for local daily runs.
- Add a clearer scoring audit trail per article.
