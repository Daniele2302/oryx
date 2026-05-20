# Finance News Pipeline

A Python-first local prototype for collecting English-language finance news from legal/free/freemium sources, then preparing it for future summarization, classification, sentiment analysis, risk flagging, alpha scoring, and local exports.

## Experimental Notice

This project is an experimental prototype. It is not investment advice, financial advice, or a trading system. Any future scores, summaries, sentiment labels, or risk flags should be treated as research signals only and independently verified.

## Legal and Compliance Notice

This project is an experimental prototype. It is not investment advice and does
not provide buy/sell/hold recommendations. Public outputs should include only
summaries, metadata, derived labels/scores, and original source URLs. They should
not export full article text.

The project should not bypass paywalls or access controls. Official Terms of Service,
rate limits, attribution requirements, data retention rules, and
commercial-use permissions for each provider must be reviewed before production
use. See [docs/LEGAL_COMPLIANCE_CHECKLIST.md](docs/LEGAL_COMPLIANCE_CHECKLIST.md).

## Project Goals

- Collect finance news metadata and article text from legal/free/freemium sources.
- Normalize articles into one consistent schema.
- Filter for English-language finance content.
- Prepare future modules for summarization, categorization, sentiment, risk detection, and experimental alpha scoring.
- Export results to CSV, JSON, and a simple local HTML report.
- Keep the core implementation in Python modules under `src/`.
- Use notebooks later only for orchestration, debugging, and exploration.

## High-Level Pipeline Flow

1. Connectors collect raw article records from RSS feeds, GDELT, finance sites, macro feeds, and optional APIs.
2. Processing modules normalize, clean, language-filter, deduplicate, and enrich records with entities.
3. NLP modules generate summaries, sentiment labels, categories, and risk flags.
4. Scoring modules assign an experimental alpha score.
5. Output modules export summaries, metadata, source URLs, and local reports.

## Normalized Article Schema

All sources are converted into one canonical internal article schema before later
processing. This gives every downstream module the same fields regardless of
whether a record came from RSS, GDELT, Yahoo Finance, Marketaux, Finnhub,
Financial Modeling Prep, Alpha Vantage, SEC EDGAR, or official macro feeds.

The schema includes source metadata, timestamps, title, URL, language, internal
text fields, entities, category, sentiment placeholders, risk placeholders, an
experimental alpha score placeholder, an `article_id`, and a `dedup_key`.
`raw_text` and `clean_text` are internal working fields for future NLP steps.
Final public exports should include summaries, metadata, labels/scores, and
source URLs, not republished full article text.

## Implemented Connectors

The prototype currently includes three simple public-metadata connectors:

- Generic RSS connector for public RSS/Atom feeds.
- Yahoo Finance RSS connector, built on top of the generic RSS connector.
- GDELT DOC API connector for public article metadata.

These connectors collect feed/API metadata such as title, source, date,
description/snippet, and source URL. They do not scrape full article pages, do
not bypass paywalls, and do not implement full-text extraction. The pipeline
output remains experimental and is not investment advice.

## Source Registry

Public sources are managed in `src/connectors/source_registry.py`. The registry
stores source definitions only; collection logic stays in connector modules.
Official RSS feeds, official APIs, and official public feed pages are preferred.
Each source includes a legal note, region, group, default enabled status, and a
per-source item limit.

Central bank and official macro sources are enabled by default where an official
RSS feed is available. Cautious publisher sources are disabled by default.
Financial Times/myFT RSS must be reviewed before use and should only use legally
accessible metadata/snippets/links associated with the user's account or public
feed pages. NPR Business/Economy feed availability should be validated from the
user's location before relying on it.

No paywall bypassing is allowed. The project must not bypass access controls,
use Selenium/browser automation, or scrape full article bodies aggressively.
Final output includes only summaries, metadata, derived labels/scores, and
original URLs. It does not export `raw_text`, `clean_text`, or full article
text. Review each source's official Terms of Service, rate limits, attribution
rules, data retention rules, and commercial-use permissions before production.

## Implemented Processing

The core processing layer now filters for English-language articles, cleans
metadata/snippet text, removes obvious duplicates by URL and title similarity,
and performs first-pass ticker/company extraction using
`data/reference/tickers.csv`. These steps are intentionally lightweight and
CPU-friendly for a local prototype.

## Categorization and Risk Detection

The prototype includes transparent rule-based categorization for `TOP PICKS`,
`AI STOCKS`, `DEALS`, `ALPHA SCORE`, `RISK ALERTS`, and `DAILY BRIEF`.
Categorization uses keyword matches, ticker/company context, and simple
heuristics. `TOP PICKS` is an editorial relevance bucket only, not financial
advice. `ALPHA SCORE` is an informational ranking category, not financial
advice.

Risk detection is keyword-based and sets `risk_flag` only when an article
contains possible warning signals such as investigations, lawsuits, downgrades,
bankruptcy, cyberattacks, recalls, or guidance cuts. A risk flag does not mean a
company is bad; it is an informational signal for review. The project remains
experimental and is not investment advice.

## Summarization

Summarization is local-first and uses a Hugging Face seq2seq model when a
compatible model is available locally. The project loads the model directly with
`AutoTokenizer` and `AutoModelForSeq2SeqLM`, then calls `model.generate()` on CPU
instead of using `pipeline("summarization")`. The default model is
`sshleifer/distilbart-cnn-12-6`, which is lightweight enough for prototyping, but
the pipeline falls back to a simple extractive summary if model loading or
inference is unavailable or too slow. Summaries are cached in
`data/cache/summary_cache.json` when caching is enabled, so repeat runs do less
work. Summaries are brief and based on available metadata/snippets; full article
text is not exported or republished.

## Experimental Alpha Score

Alpha Score is an experimental news relevance score used only to organize and
rank articles. It is not investment advice, not a recommendation to buy, sell,
or hold securities, and not a prediction of future stock performance.

The current formula is intentionally simple and transparent. It combines source
relevance, category, rule-based sentiment, ticker/company presence, event
keywords, risk signals, text quality, and freshness. Risk flags can reduce the
score, but risk articles are not automatically removed because warning signals
can still be important to review. Future versions may refine the scoring model.

## Outputs

The pipeline exports CSV, JSON, and a simple local HTML report to
`data/exports/`. Public outputs contain only summaries, metadata, source URLs,
categories, tickers, companies, sentiment fields, Alpha Score, and risk fields.
Internal fields such as `raw_text`, `clean_text`, deduplication keys, and score
component dictionaries are not exported.

The HTML report is intentionally simple: no JavaScript, no external CSS, no web
app, and no dashboard framework. It includes the Alpha Score disclaimer and is
meant for local inspection only. Alpha Score remains experimental and is not
investment advice.

## Folder Structure

- `notebooks/`: Placeholder for future notebook-based orchestration and debugging.
- `src/`: Main Python package for all pipeline logic.
- `src/connectors/`: Future source-specific collection modules.
- `src/processing/`: Future normalization, cleaning, filtering, deduplication, and entity extraction modules.
- `src/nlp/`: Future summarization, sentiment, categorization, and risk detection modules.
- `src/scoring/`: Future experimental alpha scoring module.
- `src/output/`: Future CSV, JSON, and HTML report exporters.
- `data/raw/`: Raw collected inputs.
- `data/processed/`: Cleaned and enriched intermediate data.
- `data/cache/`: Local cache files for requests or processing.
- `data/reference/`: Static reference data such as ticker lists or source mappings.
- `data/exports/`: Final CSV, JSON, and HTML outputs.
- `logs/`: Local runtime logs.

## Setup Placeholder

Create and activate a local virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the placeholder pipeline:

```bash
python run_pipeline.py
```

## Using the Notebook

The notebook is an orchestration and debugging interface only. It imports the
pipeline from `src/`, runs it, displays the public DataFrame, inspects category
and sentiment distributions, reviews risk alerts, and links to generated export
files. It is not the source of truth for pipeline logic.

After activating your virtual environment, launch JupyterLab:

```bash
jupyter lab
```

Open `notebooks/01_finance_news_pipeline.ipynb` and run the cells from top to
bottom. The notebook does not display API keys and does not export `raw_text` or
`clean_text`.

## Testing

Install dependencies and run the test suite:

```bash
pip install -r requirements.txt
pytest -q
```

Tests use small local fixtures and do not require live API calls or Hugging Face
model downloads.

## Streamlit Prototype

The Streamlit app is a thin interface over the Python modules in `src/`. It runs
the pipeline, displays the public DataFrame, shows category/sentiment/risk
views, and links or downloads generated exports. It does not contain core
pipeline logic.

Run locally:

```bash
streamlit run streamlit_app.py
```

For Streamlit Community Cloud, use `streamlit_app.py` as the app entry point.
Do not commit API keys; use Streamlit secrets or a local `.env` only where
appropriate.

Optional API keys and runtime settings can be added to a local `.env` file.
Start from `.env.example`, leave unused API keys blank, and never commit real
secrets. The pipeline is designed to run even when all optional API keys are
missing.

Some packages, especially `torch`, `newspaper3k`, or parser-related dependencies, may require macOS-specific troubleshooting. Installation issues can be handled step by step in a later setup pass.

## Output Policy

Final outputs should include only summaries, metadata, derived labels/scores, and source URLs. The project should not republish full copyrighted article text.
