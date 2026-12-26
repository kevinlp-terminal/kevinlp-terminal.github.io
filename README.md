# KEVIN LP | UK M&A Terminal

Live site: https://kevinlp-terminal.github.io

UK and US takeover tracker (UK firm offers under the Takeover Code; largest US deals, $1bn+): deal list, premiums, comps, deal health, price signal and price log.

## How it updates
A GitHub Action (`.github/workflows/refresh.yml`) runs four times every weekday. It fetches the latest prices for every live UK deal (`engine/update_prices.py`) and US deal (`engine/us_update.py`, which also backfills pre-announcement prices), logs them in `engine/UK_MA_Terminal.xlsx`, rebuilds `index.html` and publishes it. No laptop needed. Run it by hand from the Actions tab ("Refresh KEVIN LP" → Run workflow).

Deal statuses and the deal-health checks are updated by hand, with no fixed schedule.

## Deal health
- `engine/web/health_rules.py`: the full scoring rules (four checks, worst one sets the label)
- `engine/checked_deals.json`: the evidence and source links for each checked deal. Update a deal here, including its `checked` date
- `engine/web/how_section.py`: the "How this works" section, table and methodology note
- `engine/web/test_health_rules.py`: tests. Run `python web/test_health_rules.py` from `engine`

The price signal on the HLTH screen is separate and lives in `health()` in `engine/web/template.html`.

## Still missing
- Automatic reading of RNS and SEC filings
- An automatic search for new deals
- Four-check scores for the rest of the database
- Primary filing links for most US rows

Not investment advice. Public information only.
