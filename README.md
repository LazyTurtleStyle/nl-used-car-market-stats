# Dutch Used Car Market — Aggregate Statistics

**Market statistics** on price levels, depreciation curves, mileage effects and
selling times for the Dutch second-hand car market, derived from **1.46 million
adverts** observed between **30 July and 16 December 2026**.

These are aggregate statistics, not listings. No individual advert, car or
seller appears in any file. Adverts were observed across the Dutch online
second-hand car market; no individual marketplace, dealer or seller is
identified anywhere in this dataset.

**Licence:** [CC BY-NC 4.0](LICENSE) — free to use, share and build upon with
attribution, but not for commercial purposes.

## Files

| File | Rows | What it answers |
|---|---|---|
| `price_by_model_year_mileage.csv` | 15,468 | what a given model/year/mileage actually asks |
| `depreciation_by_model_year.csv` | 6,126 | how a model's price falls with age |
| `price_by_make_mileage.csv` | 584 | how price falls with mileage, per make |
| `market_composition.csv` | 1,139 | what is on offer: make × fuel × transmission × body |
| `time_to_sell_by_make.csv` | 56 | which makes move fastest |
| `time_to_sell_by_price_band.csv` | 21 | how price affects time on market |
| `feature_price_difference.csv` | 55 | price gap for CarPlay, leather, damage, … |
| `monthly_price_by_fuel.csv` | 53 | monthly market level per fuel type |

Every table reports `n`, `p25`, `median`, `p75` and `mean`. Mileage is bucketed
in 25,000 km bands, price bands in €2,500 steps.

```python
import pandas as pd
dep = pd.read_csv("aggregates/depreciation_by_model_year.csv")
dep[(dep.make == "Ford") & (dep.model == "fiesta")]
```

## Disclosure control

Two rules are enforced in `build_aggregates.py`, not left to the reader:

- **No group below 20 adverts is published at all.** A cell can never be a
  handful of cars wearing an average's clothing.
- **No minimum or maximum is published.** For a small group those approximate an
  individual listing; percentiles do not.

Verified: 0 cells below the threshold across all 8 files.

## Limitations

**Prices are asking prices.** Nothing here records what a car sold for.

**Feature flags are a lower bound.** `has_carplay` counts adverts that *mention*
CarPlay. Many sellers list no equipment at all, so "without" includes cars that
have the feature but did not advertise it. Treat `feature_price_difference.csv`
as "what adverts mentioning X ask", not as the value of X. The `mentions_damage`
row is the clearest read, since damage is rarely mentioned by accident.

**Selling times are conservative and filtered.** `days_listed` runs from first
sighting to the first sweep that confirmed the advert gone, so it overstates by
up to ~3.5 days. A scraper fault in December 2026 made some dates unreliable;
every affected row is **excluded** from the time-to-sell tables.

**Disappeared ≠ sold.** An advert can be withdrawn, expired or reposted. Around
62% of new adverts vanish within 7 days, faster than cars really change hands.

**December 2026 is incomplete.** Roughly 30% of new adverts between 1 and 15
December were never recorded. August–November are the clean months; treat the
last point in `monthly_price_by_fuel.csv` with caution.

**Model labels are parsed from advert titles**, so they group usefully but are
not a clean taxonomy: Range Rover appears as `range`, some BMWs as a chassis
code. Check `n` before trusting a label.

**One marketplace only**, private sellers and dealers mixed, with no field
distinguishing them.

## Reproducing

`build_aggregates.py` turns the per-listing dataset into these tables. The
collection and anonymisation pipeline is not public, since the intermediate
per-listing data carries seller free-text.
