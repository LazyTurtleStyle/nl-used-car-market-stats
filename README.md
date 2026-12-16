# Dutch Used Car Market — Aggregate Statistics

**Market statistics** on price levels, depreciation curves, mileage effects and
selling times for the Dutch second-hand car market, derived from **1.46 million adverts** observed between **30 July and 16 December 2026**.

These are aggregate statistics, not listings. No individual advert, car or
seller appears in any file. Adverts were observed across the Dutch online
second-hand car market; no individual marketplace, dealer or seller is
identified anywhere in this dataset.

**Licence:** [CC BY-NC 4.0](LICENSE) — free to use, share and build upon with
attribution, but not for commercial purposes.

## What's in here

| | |
|---|---|
| `aggregates/*.csv` | **This is the dataset.** Eight files, 1.2 MB. All you need. |
| `assets/*.svg` | The charts in this README. Not data. |
| `make_chart.py` | Redraws those charts from the CSVs. Runs here. |
| `build_aggregates.py`<br>`export_open_dataset.py`<br>`verify_open_dataset.py` | How the data was built and privacy-checked. These need the non-public source data, so they won't run here — they're included so the method can be audited. |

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

### Age and mileage together

A model year on its own only tells half the story. `price_by_model_year_mileage.csv`
crosses both, so you can read a specific car rather than an average one:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/golf-matrix-dark.svg">
  <img alt="Heatmap of median asking price for the Volkswagen Golf by model year and mileage band. Price falls both downward with age and rightward with mileage; a 2021 Golf with 100-125k km asks about the same as a 2023 car with similar mileage." src="assets/golf-matrix-light.svg" width="100%">
</picture>

Read along a row to price mileage, down a column to price age — and the two trade
off almost exactly. A 2021 Golf with 150–175k km asks **€17,249**; a 2017 car
with 25–50k km asks **€16,950**. Four model years younger, four mileage bands
further on, and the market lands within €300 of the same number.

Empty cells are combinations with fewer than 20 adverts, which is informative in
itself: nobody is selling a 2024 Golf with 200,000 km on it.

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

Air conditioning looks like it makes a car €4,119 cheaper. It doesn't — and the
reason generalises to the whole table.

### One mechanism, not eleven explanations

**A feature is only worth mentioning while it is still scarce.** Once it becomes
standard equipment, mentioning it no longer says anything about the car — it says
something about the seller, namely that they had nothing better to list. And the
sellers with nothing better to list have the cheaper cars.

That single rule sorts every column, and the year brackets show it happening.
Values below are the difference as a share of the asking price:

| Mentions | 1990–04 | 2005–09 | 2010–14 | 2015–19 | 2020–27 | |
|---|---|---|---|---|---|---|
| Panoramic roof | +42% | +44% | +38% | +32% | +35% | never standard |
| Leather | +53% | +54% | +41% | +29% | +11% | never standard |
| Navigation | +47% | +37% | +23% | **−16%** | **−21%** | **became standard** |
| Climate control | +28% | +25% | +25% | +7% | **−16%** | **became standard** |
| “One owner” | +33% | +32% | +10% | −1% | **−22%** | **became standard** |
| CarPlay | +17% | +21% | +9% | +8% | **−21%** | **became standard** |
| Air conditioning | −46% | −28% | −46% | −46% | −40% | long since standard |
| Damage | −100% | −61% | −71% | −73% | −19% | never a plus |

Three regimes, one cause:

- **Still a genuine option** (panoramic roof, leather) — a premium in every
  bracket, because these never became standard.
- **Crossed over during this period** (navigation, climate control, CarPlay,
  "one owner") — a premium on older cars, a discount on newer ones. The crossing
  point is the model year the feature stopped being special: around 2015 for
  navigation, around 2020 for CarPlay. On a 2022 car, nearly every example has
  navigation and a first owner, so writing it down only marks out the base trim.
- **Standard before this data starts** (air conditioning) — a discount
  throughout, never a premium at any age.

The practical reading: these columns measure **what adverts mentioning X ask**,
not what X is worth. The crossing point itself is the interesting signal — it
dates when a feature became ordinary.

Watch for the zero that isn't a zero: "one owner" shows −1% for 2015–19, which
looks like "makes no difference". It is actually the midpoint between +33% and
−22%, two strong opposite effects cancelling out.

The same table as a chart, sorted:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/feature-premium-dark.svg">
  <img alt="Horizontal bar chart of the difference in median asking price between adverts that mention a feature and those that do not, for cars built 2015 to 2019. Panoramic roof is highest at plus 5,605 euro and damage lowest at minus 5,050 euro; air conditioning and a replaced timing belt also sit on the negative side." src="assets/feature-premium-light.svg" width="100%">
</picture>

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
