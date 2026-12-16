"""Build aggregate tables from the per-listing dataset.

NOTE FOR READERS OF THE PUBLIC REPO: you do not need to run this. The CSVs in
aggregates/ are already built and are the dataset. This script needs the
per-listing database, which is not published, so running it here will fail with
"no such table: listings". It is included so the n >= 20 rule can be verified
rather than taken on trust.

The point of this file is that no individual advert survives it. Two rules make
that true, and they are enforced here rather than left to the reader:

  MIN_N        no group smaller than this is emitted at all, so a cell can never
               be one car wearing an average's clothing.
  no extremes  min/max are not published. For a small group they approximate the
               listing itself; percentiles do not.

What comes out is a description of the market -- price levels, depreciation,
mileage effects, how long things take to sell -- which is analysis rather than a
reproduction of anyone's database.

This box has under 1 GB of RAM, so every table is built by streaming a cursor
and accumulating only the numbers it needs. Nothing calls fetchall().
"""
import csv
import os
import sqlite3
import statistics as st

SRC = "/home/scraper/marktplaats/open_dataset.db"
OUT = "/home/scraper/marktplaats/publish-public/aggregates"

MIN_N = 20
SCOPE = ("price_eur BETWEEN 250 AND 250000"
         " AND mileage_km BETWEEN 1000 AND 600000"
         " AND year BETWEEN 1990 AND 2027")
# A sold-date is only usable when both ends of the interval are trustworthy.
RELIABLE = "days_listed IS NOT NULL AND sold_date_reliable=1 AND first_seen_reliable=1"


def pct(v, p):
    k = (len(v) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (k - lo))


def summarise(vals):
    v = sorted(vals)
    return {"n": len(v), "p25": pct(v, 0.25), "median": pct(v, 0.50),
            "p75": pct(v, 0.75), "mean": round(st.mean(v))}


def write(name, rows, fields):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"  {name:<36} {len(rows):>7,} rijen", flush=True)


def grouped(conn, select, where, keyfn, valfn):
    """Stream one query and bucket values by key, holding only the values."""
    g = {}
    for row in conn.execute(f"SELECT {select} FROM listings WHERE {where}"):
        k = keyfn(row)
        if k is None:
            continue
        g.setdefault(k, []).append(valfn(row))
    return g


def emit(g, keyfields, keyorder=None):
    out = []
    for k, v in g.items():
        if len(v) < MIN_N:
            continue
        rec = dict(zip(keyfields, k if isinstance(k, tuple) else (k,)))
        rec.update(summarise(v))
        out.append(rec)
    out.sort(key=keyorder or (lambda r: tuple(str(r[f]) for f in keyfields)))
    return out


def kmb(km):
    b = min(int(km // 25000) * 25, 300)
    return f"{b}k-{b+25}k"


def main():
    os.makedirs(OUT, exist_ok=True)
    conn = sqlite3.connect(SRC)
    stats = ["n", "p25", "median", "p75", "mean"]

    print("1/8 prijs per model/bouwjaar/km ...", flush=True)
    g = grouped(conn, "make, model, year, mileage_km, price_eur",
                f"{SCOPE} AND model IS NOT NULL",
                lambda r: (r[0], r[1], r[2], kmb(r[3])), lambda r: r[4])
    write("price_by_model_year_mileage.csv",
          emit(g, ["make", "model", "year", "mileage_bucket_km"]),
          ["make", "model", "year", "mileage_bucket_km"] + stats)
    g.clear()

    print("2/8 afschrijving per model/bouwjaar ...", flush=True)
    g = grouped(conn, "make, model, year, price_eur",
                f"{SCOPE} AND model IS NOT NULL",
                lambda r: (r[0], r[1], r[2]), lambda r: r[3])
    write("depreciation_by_model_year.csv",
          emit(g, ["make", "model", "year"]),
          ["make", "model", "year"] + stats)
    g.clear()

    print("3/8 prijs per merk/km ...", flush=True)
    g = grouped(conn, "make, mileage_km, price_eur", SCOPE,
                lambda r: (r[0], kmb(r[1])), lambda r: r[2])
    write("price_by_make_mileage.csv",
          emit(g, ["make", "mileage_bucket_km"]),
          ["make", "mileage_bucket_km"] + stats)
    g.clear()

    print("4/8 verkoopduur per prijsklasse ...", flush=True)
    g = grouped(conn, "price_eur, days_listed", f"{SCOPE} AND {RELIABLE}",
                lambda r: min(int(r[0] // 2500) * 2500, 50000), lambda r: r[1])
    out = [{"price_band_eur": f"{b}-{b+2500}", **summarise(v)}
           for b, v in sorted(g.items()) if len(v) >= MIN_N]
    write("time_to_sell_by_price_band.csv", out, ["price_band_eur"] + stats)
    g.clear()

    print("5/8 verkoopduur per merk ...", flush=True)
    g = grouped(conn, "make, days_listed", f"{SCOPE} AND {RELIABLE}",
                lambda r: r[0], lambda r: r[1])
    write("time_to_sell_by_make.csv",
          emit(g, ["make"], keyorder=lambda r: r["median"]), ["make"] + stats)
    g.clear()

    print("6/8 prijsverschil per kenmerk ...", flush=True)
    feats = ["has_carplay", "has_navi", "has_airco", "has_climate", "has_leather",
             "has_towbar", "has_panoroof", "has_camera", "mentions_damage",
             "mentions_first_owner", "mentions_timing_belt"]
    brackets = [(1990, 2004), (2005, 2009), (2010, 2014), (2015, 2019), (2020, 2027)]
    out = []
    for f in feats:
        acc = {}
        for yr, flag, price in conn.execute(
                f"SELECT year, {f}, price_eur FROM listings WHERE {SCOPE}"):
            for lo, hi in brackets:
                if lo <= yr <= hi:
                    acc.setdefault((lo, hi, bool(flag)), []).append(price)
                    break
        for lo, hi in brackets:
            w = acc.get((lo, hi, True), [])
            wo = acc.get((lo, hi, False), [])
            if len(w) < MIN_N or len(wo) < MIN_N:
                continue
            a, b = summarise(w), summarise(wo)
            out.append({"feature": f, "year_range": f"{lo}-{hi}",
                        "n_with": a["n"], "median_with": a["median"],
                        "n_without": b["n"], "median_without": b["median"],
                        "median_difference": a["median"] - b["median"]})
    write("feature_price_difference.csv", out,
          ["feature", "year_range", "n_with", "median_with", "n_without",
           "median_without", "median_difference"])

    print("7/8 maandniveau per brandstof ...", flush=True)
    g = grouped(conn, "first_seen, fuel, price_eur",
                f"{SCOPE} AND first_seen_reliable=1 AND first_seen IS NOT NULL",
                lambda r: (r[0][:7], r[1] or "unknown"), lambda r: r[2])
    write("monthly_price_by_fuel.csv",
          emit(g, ["month", "fuel"]), ["month", "fuel"] + stats)
    g.clear()

    print("8/8 marktsamenstelling ...", flush=True)
    out = [{"make": a, "fuel": b, "transmission": c, "body": d, "n": n}
           for a, b, c, d, n in conn.execute(
               f"SELECT make, COALESCE(fuel,'unknown'), COALESCE(transmission,'unknown'),"
               f" COALESCE(body,'unknown'), COUNT(*) FROM listings WHERE {SCOPE}"
               f" GROUP BY 1,2,3,4 HAVING COUNT(*) >= {MIN_N} ORDER BY 5 DESC")]
    write("market_composition.csv", out,
          ["make", "fuel", "transmission", "body", "n"])

    conn.close()
    print(f"\nklaar -> {OUT}   (drempel n >= {MIN_N}, geen min/max)")


if __name__ == "__main__":
    main()
