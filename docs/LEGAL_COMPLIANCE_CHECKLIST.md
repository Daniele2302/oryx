# Legal and Compliance Checklist

## 1. Disclaimer

This document is not legal advice. The developer/operator must review the official Terms of Service, licenses, documentation, and usage policies for each source/API before production use. Production deployment may require review by a qualified lawyer. Provider terms, rate limits, attribution requirements, and commercial-use permissions can change over time.

## 2. Data Source Review Table

| Source/API | Access method | API key required | Full text collected? | Final output includes full text? | Allowed use checked? | Rate limits checked? | Attribution/source link included? | Notes / action required |
|---|---|---:|---:|---:|---:|---:|---:|---|
| GDELT | Public DOC API metadata | No | No | No | Needs official ToS review before production | Check current limits | Yes | Use only metadata/snippets unless terms permit more. Respect rate limits. |
| Yahoo Finance RSS | Public RSS feed | No | No | No | Needs official ToS review before production | Check current limits | Yes | Do not scrape Yahoo pages. Keep source URL attribution. |
| Marketaux | Provider API | Yes | No by default | No | Needs official ToS review before production | Check plan limits | Yes | Confirm commercial use, storage, summaries, and redistribution rules. |
| Finnhub | Provider API | Yes | No by default | No | Needs official ToS review before production | Check plan limits | Yes | Confirm attribution and data retention requirements. |
| Alpha Vantage | Provider API | Yes | No by default | No | Needs official ToS review before production | Check plan limits | Yes | Confirm redistribution and commercial use permissions. |
| Financial Modeling Prep | Provider API | Yes | No by default | No | Needs official ToS review before production | Check plan limits | Yes | Confirm plan-specific rights and attribution requirements. |
| SEC EDGAR | Official public source/API | No | No by default | No | Needs official policy review before production | Check fair-access policy | Yes | Respect SEC fair access guidance and identify user agent if required. |
| Federal Reserve RSS | Public RSS feed | No | No | No | Needs official policy review before production | Check current guidance | Yes | Use feed metadata/snippets and preserve source URLs. |
| ECB RSS | Public RSS feed | No | No | No | Needs official policy review before production | Check current guidance | Yes | Use feed metadata/snippets and preserve source URLs. |
| BIS RSS | Public RSS feed | No | No | No | Needs official policy review before production | Check current guidance | Yes | Add only after reviewing current terms and rate guidance. |
| Nasdaq RSS | Public RSS feed, if added | No | No | No | Needs official ToS review before production | Check current limits | Yes | Do not republish full articles. Verify RSS usage terms. |
| Any other RSS feed used by the project | Public RSS/Atom feed | Usually no | No | No | Needs official ToS review before production | Check current limits | Yes | Use only metadata/snippets unless terms permit more. Do not republish full articles. |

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
