# Dutch Used Car Market — Aggregate Statistics

**Market statistics** on price levels, depreciation curves, mileage effects and
selling times for the Dutch second-hand car market, derived from **1.46 million adverts** observed between **30 July and 16 December 2026**.

These are aggregate statistics, not listings. No individual advert, car or
seller appears in any file. Adverts were observed across the Dutch online
second-hand car market; no individual marketplace, dealer or seller is
identified anywhere in this dataset.

**Licence:** [CC BY-NC 4.0](LICENSE) — free to use, share and build upon with
attribution, but not for commercial purposes.

## What it looks like

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/depreciation-dark.svg">
  <img alt="Median asking price by model year for Volkswagen Golf, BMW 3-serie and Ford Fiesta, 2010 to 2024. All three curves fall steadily with age; the BMW starts highest at about EUR 41,000 for a 2024 car and the Fiesta lowest at about EUR 17,000." src="assets/depreciation-light.svg" width="100%">
</picture>

Three model lines, fifteen years, straight out of
`depreciation_by_model_year.csv` — eleven lines of pandas:

```python
import pandas as pd, matplotlib.pyplot as plt

dep = pd.read_csv("aggregates/depreciation_by_model_year.csv")
fig, ax = plt.subplots(figsize=(9, 4.4))

for (make, model), colour in [(("Volkswagen", "golf"), "#2a78d6"),
                              (("BMW", "3-serie"),     "#eb6834"),
                              (("Ford", "fiesta"),     "#1baf7a")]:
    d = dep[(dep.make == make) & (dep.model == model)].sort_values("year")
    ax.plot(d.year, d["median"], color=colour, lw=2, label=f"{make} {model}")

ax.set_ylabel("Median asking price (EUR)")
ax.legend(frameon=False)
```

Each point is a median over at least 20 adverts — the Fiesta line alone rests on
about 14,000 of them, so the curve is a market level rather than a few listings.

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

## Questions it can answer

- *What should a 2016 Golf with 90,000 km be asking?* →
  `price_by_model_year_mileage.csv`
- *How fast does a model lose value, and where does the curve flatten?* →
  `depreciation_by_model_year.csv`
- *What does an extra 25,000 km cost, per make?* → `price_by_make_mileage.csv`
- *Does a panoramic roof show up in the asking price?* →
  `feature_price_difference.csv`
- *Which makes sit longest before disappearing?* → `time_to_sell_by_make.csv`

### A worked example, and a trap

From `feature_price_difference.csv`, cars built 2015–2019, median asking price
difference between adverts that mention a feature and those that do not:

| Mentions | Difference | n (with) |
|---|---|---|
| panoramic roof | **+€5,605** | 21,681 |
| leather | **+€4,890** | 34,843 |
| reversing camera | +€2,550 | 53,927 |
| CarPlay | +€1,000 | 36,624 |
| damage | **−€5,050** | 2,159 |
| **air conditioning** | **−€4,119** | 68,590 |

The last row is the trap. Air conditioning does not make a car cheaper — adverts
that *advertise* air conditioning are cheaper cars, because at this age a/c is
only worth mentioning at the bottom of the market, while expensive cars list
climate control instead (which shows +€955). Same story for `mentions_timing_belt`
(−€4,305): a replaced belt is a selling point for a tired car, not a feature of a
fresh one.

So these columns measure **what adverts mentioning X ask**, not the value of X.
That is a genuinely useful signal — it just is not the one the column name
suggests. Read `Limitations` before drawing conclusions.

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

## Reproducing, and checking the privacy claim

The anonymisation is published so it can be checked rather than trusted:

| Script | What it does |
|---|---|
| `export_open_dataset.py` | turns raw adverts into per-listing rows — the step that drops the free text |
| `verify_open_dataset.py` | scans every text value in every column for PII; exits non-zero on one hit |
| `build_aggregates.py` | per-listing rows → these tables, enforcing the n ≥ 20 rule |
| `make_chart.py` | renders the chart above |

Read `export_open_dataset.py` to see exactly which columns are kept: the
`description`, `url`, `item_id` and raw `title` fields are never selected into
the output, so the free text has no path into the published files.

The collection script is **not** published. That is not a privacy decision — it
carries no personal data — but a ready-made scraper for a specific site is not
something to hand out.

### Can anything be reverse-engineered out of this?

Short answer: you can learn things about cars, never about people.

**The identifying fields are absent, not obfuscated.** No file here has a column
for city, seller, advert date, licence plate, phone number or advert id — look at
the headers. Even a perfect reconstruction of one row yields "a 2013 hatchback,
100–125k km, around €5,000", which describes a car, not a person.

**Small-group protection holds.** The smallest group in any table is n = 20,
checked across all eight files.

**One thing is inferable, and it is worth stating.** Summing the mileage buckets
for a model/year and comparing to the model/year total reveals a remainder — in
1,004 of 6,126 cases that remainder is between 1 and 19 adverts, i.e. cars in
mileage buckets too small to publish. What that tells you is "some cars of this
model/year had unusual mileage". It carries no price, no location, no date and
no identity, so it does not get you closer to any individual advert or seller.
