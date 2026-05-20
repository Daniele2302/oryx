# Legal and Compliance Checklist

## 1. Disclaimer

This document is not legal advice. The developer/operator must review the official Terms of Service, licenses, documentation, and usage policies for each source/API before production use. Production deployment may require review by a qualified lawyer. Provider terms, rate limits, attribution requirements, and commercial-use permissions can change over time.

## 2. Data Source Review Table

| Source/API | Access method | API key required? | Requires account? | Enabled by default? | Full text collected? | Final output includes full text? | Rate limits checked? | Terms checked? | Action required |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| GDELT | Public DOC API metadata | No | No | Yes | No | No | Check current limits | Review official terms before production | Use only metadata/snippets/link and respect rate limits. |
| Yahoo Finance RSS | Public RSS feed | No | No | Yes | No | No | Check current limits | Review official terms before production | Use RSS metadata/snippets/link only. Do not scrape Yahoo pages. |
| Marketaux | Provider API | Yes | No | No | No by default | No | Check plan limits | Review official terms before production | Confirm commercial use, storage, summaries, and redistribution rules. |
| Finnhub | Provider API | Yes | No | No | No by default | No | Check plan limits | Review official terms before production | Confirm attribution and data retention requirements. |
| Alpha Vantage | Provider API | Yes | No | No | No by default | No | Check plan limits | Review official terms before production | Confirm redistribution and commercial use permissions. |
| Financial Modeling Prep | Provider API | Yes | No | No | No by default | No | Check plan limits | Review official terms before production | Confirm plan-specific rights and attribution requirements. |
| SEC EDGAR | Official public source/API | No | No | No | No by default | No | Check fair-access policy | Review official policy before production | Respect SEC fair access guidance and identify user agent if required. |
| Federal Reserve RSS | Official public RSS feed | No | No | Yes | No | No | Check current guidance | Review official policy before production | Use metadata/snippets/link only. Preserve source URLs. |
| ECB RSS | Official public RSS feed | No | No | Yes | No | No | Check current guidance | Review official policy before production | Use metadata/snippets/link only. Preserve source URLs. |
| Bank of England | Official RSS feed | No | No | Yes | No | No | Check current guidance | Review official terms before production | Use metadata/snippets/link only. Preserve source URLs. |
| Bank of Japan | Official RSS/What's New feed | No | No | Yes | No | No | Check current guidance | Review official terms before production | Use metadata/title/link only and filter English if available. |
| Bank of Canada | Official RSS feed | No | No | Yes | No | No | Check current guidance | Review official terms before production | Use metadata/snippets/link only. Preserve source URLs. |
| Swiss National Bank | Official RSS/calendar/media feed | No | No | No until stable endpoint confirmed | No | No | Check current guidance | Review official terms before production | Use metadata/snippets/link only. Preserve source URLs. Current endpoint requires verification before enabling. |
| Reserve Bank of Australia | Official RSS feed | No | No | No until access confirmed | No | No | Check current guidance | Review official terms before production | Use metadata/snippets/link only. Preserve source URLs. Current feed access requires verification before enabling. |
| Norges Bank | Official RSS feed | No | No | No until stable endpoint confirmed | No | No | Check current guidance | Review official terms before production | Use metadata/snippets/link only. Preserve source URLs. Current endpoint requires verification before enabling. |
| BIS RSS | Official RSS feed | No | No | No until stable endpoint confirmed | No | No | Check current guidance | Review official terms before production | Use metadata/snippets/link only. Preserve source URLs. Current endpoint requires verification before enabling. |
| IMF | Official RSS/news feed page | No | No | No until stable endpoint confirmed | No | No | Check current guidance | Review official terms before production | Use official IMF RSS/news feeds only. Verify stable endpoint before enabling. |
| World Bank | Official public news API/RSS, if confirmed | No by default | No | No until stable endpoint confirmed | No | No | Check current guidance | Review official terms before production | Use official public API/RSS only. Verify endpoint before enabling. |
| Asian Development Bank | Official RSS feed | No | No | No until access confirmed | No | No | Check current guidance | Review official terms before production | Use metadata/snippets/link only. Note ADB RSS terms before production. Current feed access requires verification before enabling. |
| NPR Business / Economy | Public RSS feed | No | No | Yes | No | No | Check current limits | Review official terms before production | Validate feed availability from the user's location. Use metadata/snippets/link only. |
| Marketplace | Public RSS feed | No | No | No until access confirmed | No | No | Check current limits | Review official terms before production | Use metadata/snippets/link only. Preserve source URLs. Current feed access requires verification before enabling. |
| Nasdaq Trader RSS | Official RSS feed | No | No | No until feed format confirmed | No | No | Check current limits | Review official terms before production | Use metadata/snippets/link only. Do not republish full articles. Current feed format requires verification before enabling. |
| Financial Times / myFT RSS | Account/public RSS metadata, if legally accessible | No API key by default | Yes for myFT | No | No | No | Check account/feed limits | Review FT terms before any production/commercial use | Do not bypass paywalls. Use metadata/snippets/link only. Do not export full text. |
| Le Monde English | RSS feed, if terms permit intended use | No | No | No | No | No | Check current limits | Review official terms before production | Many publisher feeds may be personal/non-commercial only. Use metadata/snippets/link only. |
| TechCrunch Startups | RSS feed | No | No | No | No | No | Check current limits | Review official terms before production | Optional source. Use metadata/snippets/link only. |
| Crunchbase News | RSS feed | No | No | No | No | No | Check current limits | Review official terms before production | Optional source. Use metadata/snippets/link only. |
| EU-Startups | RSS feed | No | No | No | No | No | Check current limits | Review official terms before production | Optional source. Use metadata/snippets/link only. |
| Any other RSS feed used by the project | Public RSS/Atom feed | Usually no | Usually no | Confirm in registry | No | No | Check current limits | Review official terms before production | Use only metadata/snippets/link unless terms permit more. Do not export full text. |

## 3. Output Policy

- Final exports must include only summaries, metadata, derived labels/scores, and the original source URL.
- `raw_text` and `clean_text` are internal-only fields.
- Full article bodies must not be included in CSV, JSON, or HTML reports.
- Summaries should be short and should not substitute for the original source.
- Source links must be preserved so readers can visit the original publisher.

## 4. Scraping Policy

- Do not bypass paywalls.
- Do not bypass access controls.
- Do not use aggressive scraping.
- Prefer official APIs, RSS feeds, and public metadata endpoints.
- Avoid copying full copyrighted articles.
- If full text is ever used for summarization, it must be legally accessible and must not be exported.

## 5. API Key and Account Policy

- Store API keys only in `.env`.
- Never commit `.env` to git.
- Respect provider rate limits.
- Check whether commercial use is allowed.
- Check attribution requirements.
- Check data retention rules.

## 6. Financial Compliance / Investment Advice Policy

- This prototype is not investment advice.
- Alpha Score is only an experimental news relevance score.
- Do not describe Alpha Score as a trading signal.
- Do not use buy/sell/hold language as a recommendation.
- Do not present rankings as recommendations.
- Include disclaimers in README and HTML output.

## 7. Pre-Production Checklist

- [ ] Review official Terms of Service for each provider
- [ ] Confirm commercial use permissions
- [ ] Confirm redistribution permissions
- [ ] Confirm attribution requirements
- [ ] Confirm rate limits
- [ ] Confirm data retention limits
- [ ] Confirm whether summaries are permitted
- [ ] Confirm whether snippets can be stored
- [ ] Confirm whether full text can be temporarily processed
- [ ] Confirm no full text is exported
- [ ] Confirm source URLs are included
- [ ] Confirm disclaimers are visible
- [ ] Consult a qualified lawyer if moving to production
