# Smart Investor Next

Mobile-first PWA foundation for an automated India + US investment research platform.

## Current status
This is the **application foundation only**. It is not yet a live stock scanner and it does not make live BUY/HOLD/SELL recommendations. The dashboard deliberately shows setup status rather than fabricated sample picks.

## Planned architecture
- Static PWA frontend hosted on GitHub Pages
- Scheduled research/data pipeline using GitHub Actions
- Source adapters for public company filings and fund disclosures
- Evidence-backed scoring and risk classification
- Optional company search; automatic market discovery must work without user-entered tickers
- Private portfolio data stored locally in the browser

## Safety and data quality
- No broker login, password, OTP, or trade execution
- Every future recommendation must show source, date, freshness and confidence
- Missing or stale evidence must result in `Insufficient Data`, not a guessed score
- Public data availability and reuse terms vary by provider; respect exchange and provider terms
- This app is research support, not a guarantee of returns or personalised regulated investment advice

## Deploy
Enable GitHub Pages from `Settings -> Pages -> Deploy from a branch -> main -> /(root)`.
