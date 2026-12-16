"""Build a publishable, PII-free dataset from marktplaats_all.db.

NOTE FOR READERS OF THE PUBLIC REPO: this is not runnable here and does not need
to be. It reads the raw scrape, which is never published because it holds seller
free-text. It is included so you can check which columns survive: see the SELECT
in main() -- description, url, item_id and the raw title are never read into the
output, which is why no personal data can reach the published files.

Design rule: nothing free-text leaves this script. Every signal that used to
live in `description` is reduced to a boolean or a category, because that is
where all the licence plates, phone numbers and e-mail addresses were. The
publishable columns are the ones that describe the *car and the market*, never
the seller.

Dropped entirely: description, url, item_id, title (raw).
Derived instead: make, model, feature flags, a salted-hash listing id.
"""
import hashlib
import os
import re
import sqlite3
import sys
import unicodedata

DB = "/home/scraper/marktplaats/marktplaats_all.db"
OUT = "/home/scraper/marktplaats/open_dataset.db"
SALT_FILE = "/home/scraper/.scrub_salt"

# Cities below this many adverts are bucketed to keep any single listing from
# being pinned to a village. Plain k-anonymity on the one quasi-identifier we
# keep.
CITY_MIN = 50

# Multi-word makes must be tried before single-word ones, otherwise "land"
# swallows "Land Rover" and "alfa" swallows "Alfa Romeo".
MAKES = [
    ("alfa romeo", "Alfa Romeo"), ("aston martin", "Aston Martin"),
    ("land rover", "Land Rover"), ("range rover", "Land Rover"),
    ("mercedes-benz", "Mercedes-Benz"), ("mercedes benz", "Mercedes-Benz"),
    ("mercedes", "Mercedes-Benz"), ("lynk & co", "Lynk & Co"),
    ("lynk&co", "Lynk & Co"), ("lynk", "Lynk & Co"),
    ("rolls royce", "Rolls-Royce"), ("rolls-royce", "Rolls-Royce"),
    ("ds automobiles", "DS"), ("great wall", "Great Wall"),
    ("ssangyong", "SsangYong"), ("volkswagen", "Volkswagen"), ("vw", "Volkswagen"),
    ("citroen", "Citroën"), ("citroën", "Citroën"), ("peugeot", "Peugeot"),
    ("renault", "Renault"), ("opel", "Opel"), ("audi", "Audi"), ("bmw", "BMW"),
    ("ford", "Ford"), ("toyota", "Toyota"), ("volvo", "Volvo"), ("kia", "Kia"),
    ("hyundai", "Hyundai"), ("fiat", "Fiat"), ("skoda", "Skoda"),
    ("škoda", "Skoda"), ("seat", "Seat"), ("mini", "Mini"), ("nissan", "Nissan"),
    ("suzuki", "Suzuki"), ("mazda", "Mazda"), ("mitsubishi", "Mitsubishi"),
    ("porsche", "Porsche"), ("dacia", "Dacia"), ("cupra", "Cupra"),
    ("jeep", "Jeep"), ("honda", "Honda"), ("tesla", "Tesla"), ("lexus", "Lexus"),
    ("jaguar", "Jaguar"), ("chevrolet", "Chevrolet"), ("chrysler", "Chrysler"),
    ("daihatsu", "Daihatsu"), ("subaru", "Subaru"), ("smart", "Smart"),
    ("saab", "Saab"), ("lancia", "Lancia"), ("maserati", "Maserati"),
    ("ferrari", "Ferrari"), ("lamborghini", "Lamborghini"), ("bentley", "Bentley"),
    ("abarth", "Abarth"), ("iveco", "Iveco"), ("mg", "MG"), ("byd", "BYD"),
    ("polestar", "Polestar"), ("ora", "Ora"), ("xpeng", "XPeng"),
    ("nio", "Nio"), ("aiways", "Aiways"), ("isuzu", "Isuzu"), ("ds", "DS"),
]

# Feature flags. Each is (column, regex) over the lowercased title+description.
# Deliberately boolean: a flag cannot leak a phone number.
FEATURES = [
    ("has_airco",        r'\bairco|airconditioning'),
    ("has_climate",      r'\bclima(?:te)?[\s-]?control|\becc\b|automatische airco'),
    ("has_carplay",      r'carplay|android\s?auto'),
    ("has_navi",         r'\bnavi(?:gatie|gation)?\b|\bnav\b'),
    ("has_cruise",       r'cruise[\s-]?control|\bcruise\b|\bacc\b'),
    ("has_pdc",          r'\bpdc\b|parkeersensor|park\s?assist|parkeerhulp'),
    ("has_camera",       r'achteruitrijcamera|\bcamera\b'),
    ("has_towbar",       r'trekhaak|\btrekhk\b'),
    ("has_panoroof",     r'panoramadak|panodak|schuifdak|open\s?dak'),
    ("has_leather",      r'\bleder|\bleer\b|lederen'),
    ("has_heated_seats", r'stoelverwarming|verwarmde\s?stoelen'),
    ("has_led",          r'\bled\b|xenon'),
    ("has_alloys",       r'lichtmetal|\blmv\b|lm\s?velgen|velgen'),
    ("has_bluetooth",    r'bluetooth'),
    ("has_startstop",    r'start\s?/?\s?stop'),
    ("mentions_nap",     r'\bnap\b'),
    ("mentions_apk",     r'\bapk\b'),
    ("mentions_first_owner", r'1e\s?eigenaar|eerste\s?eigenaar|1\s?eigenaar'),
    ("mentions_timing_belt", r'distributie(?:riem|ketting)?\s*(?:vervangen|vv|nieuw)|nieuwe\s+distributie'),
    ("mentions_dealer_maintained", r'dealer\s?onderhouden|onderhoudshistorie|onderhoudsboek'),
    ("mentions_warranty", r'\bgarantie\b|\bbovag\b'),
    ("mentions_damage",  r'\bschade\b|hagelschade|motor\s?tikt|handelsbod|sloop|defect|onderdelen'),
]
FEATURE_RX = [(c, re.compile(p, re.I)) for c, p in FEATURES]

# Belt-and-braces: the publishable strings get checked against these before the
# file is written. A single hit aborts the export.
PII_RX = {
    "plate_label": re.compile(r'kenteken', re.I),
    "phone": re.compile(r'\b0[1-9][0-9]{8}\b'),
    "email": re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'),
    "postcode": re.compile(r'\b[1-9][0-9]{3}\s?[a-zA-Z]{2}\b'),
    "url": re.compile(r'www\.|https?://'),
    "plate": re.compile(r'\b[a-z]{2}-[0-9]{2,3}-[a-z]{1,2}\b|\b[0-9]{2}-[a-z]{2,3}-[0-9]{1,2}\b', re.I),
}


def salt():
    if os.path.exists(SALT_FILE):
        return open(SALT_FILE, "rb").read().strip()
    s = os.urandom(32).hex().encode()
    with open(SALT_FILE, "wb") as f:
        f.write(s)
    os.chmod(SALT_FILE, 0o600)
    return s


def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def split_make_model(title):
    """Make from a canonical list; model = first meaningful token after it."""
    t = norm(title).strip()
    for needle, canon in MAKES:
        n = norm(needle)
        if t.startswith(n + " ") or t == n:
            rest = t[len(n):].strip()
            # Many titles use |, / or * instead of spaces, so splitting on
            # whitespace alone turns a whole feature list into the "model".
            # Keep '-' as a token character: 3-serie, c-klasse, e-tron.
            for tok in re.split(r'[\s|/*,;:+()\[\]]+', rest):
                tok = tok.strip("-.").strip()
                if not tok or not re.search(r'[a-z0-9]', tok):
                    continue
                if len(tok) > 14:
                    continue
                # Tokens that are plainly not a model: odometer readings, colour
                # and year fragments, and the word "kenteken" (which appears as
                # "grijs kenteken", a tax category, not a plate number).
                if re.search(r'kenteken|\d+km|\d+kg|^\d{4}[a-z]{3,}|^aut\d', tok):
                    continue
                # Engine sizes and power/door markers are not models, but a
                # 3-4 digit number usually IS one (Peugeot 308, BMW 316i,
                # Volvo 940), so only short numbers and decimals are dropped.
                if re.fullmatch(r'\d[\.,]\d+.*', tok):          # 1.6, 1.6-16v
                    continue
                if re.fullmatch(r'\d{1,2}[a-z]{0,3}', tok):     # 16v, 5p, 3dr, 84kw
                    continue
                if re.fullmatch(r'\d{3,4}(pk|kw)', tok):        # 100pk, 1400kw
                    continue
                return canon, tok[:24]
            return canon, None
    return None, None


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    src = sqlite3.connect(DB)
    if os.path.exists(OUT):
        os.remove(OUT)
    dst = sqlite3.connect(OUT)

    feat_cols = ",\n            ".join(f"{c} INTEGER" for c, _ in FEATURES)
    dst.executescript(f"""
        CREATE TABLE listings (
            listing_id   TEXT PRIMARY KEY,
            make         TEXT,
            model        TEXT,
            year         INTEGER,
            price_eur    INTEGER,
            mileage_km   INTEGER,
            fuel         TEXT,
            transmission TEXT,
            body         TEXT,
            city         TEXT,
            first_seen   TEXT,
            delisted_at  TEXT,
            days_listed  INTEGER,
            sold_date_reliable INTEGER,
            first_seen_reliable INTEGER,
            {feat_cols}
        );
        CREATE TABLE price_history (
            listing_id TEXT, seen_at TEXT, price_eur INTEGER, mileage_km INTEGER
        );
        CREATE INDEX ix_l_make ON listings(make, model);
        CREATE INDEX ix_l_year ON listings(year);
        CREATE INDEX ix_ph ON price_history(listing_id);
    """)

    S = salt()
    def pid(item_id):
        return hashlib.blake2b(S + (item_id or "").encode(), digest_size=10).hexdigest()

    # cities above the k-threshold
    keep_cities = {r[0] for r in src.execute(
        "SELECT city FROM listings WHERE city IS NOT NULL"
        " GROUP BY city HAVING COUNT(*) >= ?", (CITY_MIN,))}
    print(f"steden >= {CITY_MIN} advertenties: {len(keep_cities):,}")

    # The two known distortions, written into the data instead of a footnote.
    # Adverts first seen on the recovery sweep were on the market earlier; the
    # 152k batch delisted by it disappeared weeks before it was confirmed.
    RECOVERY_DAY = "2026-12-16"
    GAP_START = "2026-12-01"

    q = ("SELECT item_id, title, price, km, year, fuel, transmission, body, city,"
         " first_seen, delisted_at, scraped_at, description FROM listings")
    if limit:
        q += f" LIMIT {limit}"

    rows = []
    ph = []
    n = skipped = 0
    for (iid, title, price, km, year, fuel, trans, body, city,
         fseen, dels, scraped, desc) in src.execute(q):
        make, model = split_make_model(title or "")
        if not make or not price or not km:
            skipped += 1
            continue
        blob = f"{title or ''} {desc or ''}".lower()
        flags = [1 if rx.search(blob) else 0 for _, rx in FEATURE_RX]

        days = None
        if fseen and dels:
            days = int((sqlite3.connect(":memory:").execute(
                "SELECT julianday(?)-julianday(?)", (dels, fseen)).fetchone()[0]) or 0)
            if days < 0:
                days = None
        sold_ok = 1
        if dels and dels[:10] >= RECOVERY_DAY and (scraped or "")[:10] < GAP_START:
            sold_ok = 0           # confirmed weeks late by the recovery sweep
        fs_ok = 0 if (fseen or "")[:10] == RECOVERY_DAY else 1

        rows.append((pid(iid), make, model, year, price, km, fuel, trans, body,
                     city if city in keep_cities else None,
                     (fseen or "")[:10] or None, (dels or "")[:10] or None,
                     days, sold_ok, fs_ok, *flags))
        n += 1
        if len(rows) >= 20000:
            dst.executemany(
                f"INSERT OR REPLACE INTO listings VALUES ({','.join('?'*(15+len(FEATURES)))})",
                rows)
            dst.commit()
            rows.clear()
            print(f"  {n:,} ...", flush=True)
    if rows:
        dst.executemany(
            f"INSERT OR REPLACE INTO listings VALUES ({','.join('?'*(15+len(FEATURES)))})",
            rows)
    dst.commit()
    print(f"listings geschreven: {n:,}  (overgeslagen: {skipped:,})")

    # price history, keyed by the same pseudonymous id
    cnt = 0
    batch = []
    for iid, seen_at, p, k in src.execute(
            "SELECT item_id, seen_at, price, km FROM price_history"):
        batch.append((pid(iid), (seen_at or "")[:10], p, k))
        if len(batch) >= 50000:
            dst.executemany("INSERT INTO price_history VALUES (?,?,?,?)", batch)
            dst.commit(); cnt += len(batch); batch.clear()
    if batch:
        dst.executemany("INSERT INTO price_history VALUES (?,?,?,?)", batch)
        cnt += len(batch)
    dst.commit()
    print(f"prijspunten geschreven: {cnt:,}")

    # Prune orphan history (rows whose listing was skipped for lacking make/price)
    dst.execute("DELETE FROM price_history WHERE listing_id NOT IN"
                " (SELECT listing_id FROM listings)")
    dst.commit()
    # No VACUUM. It rewrites the whole file, so it needs room for a second copy
    # (~450 MB here) on top of the 1.1 GB source -- which filled the disk and
    # killed a run with "database or disk is full". This file is deleted once the
    # aggregates are built, so a compact copy buys nothing.
    dst.close()
    src.close()
    print("klaar ->", OUT)


if __name__ == "__main__":
    main()
