"""Prove the published dataset carries no personal data.

NOTE FOR READERS OF THE PUBLIC REPO: this needs the per-listing database, which
is not published, so it will not run here. It is included so the detection
patterns themselves can be inspected -- they are what gates every release, and
they have twice refused one.

Runs the same patterns that found the PII in the source over every text value
in the export, column by column, and additionally re-runs them over the source
to show the before/after. Exits non-zero on any hit, so it can gate a release.
"""
import re
import sqlite3
import sys

SRC = "/home/scraper/marktplaats/marktplaats_all.db"
OUT = "/home/scraper/marktplaats/open_dataset.db"

PATTERNS = {
    "kenteken-label": re.compile(r'kenteken', re.I),
    "kenteken-patroon": re.compile(
        r'\b[a-z]{2}-[0-9]{2,3}-[a-z]{1,2}\b|\b[0-9]{2}-[a-z]{2,3}-[0-9]{1,2}\b'
        r'|\b[a-z]{1,3}-[a-z]{2}-[0-9]{2}\b', re.I),
    "telefoonnummer": re.compile(r'\b0[1-9][0-9]{8}\b'),
    "e-mailadres": re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'),
    # The trailing \b matters: without it "1750tbi" (an Alfa Romeo model) reads
    # as postcode "1750 TB". A real postcode is not glued to further letters.
    "postcode": re.compile(r'\b[1-9][0-9]{3}\s?[a-zA-Z]{2}\b(?![a-zA-Z0-9])'),
    "website/url": re.compile(r'www\.|https?://'),
    "IBAN": re.compile(r'\bNL[0-9]{2}[A-Z]{4}[0-9]{10}\b'),
}


# Documented, narrow exemptions. `model` holds a single derived token of at
# most 14 characters, and type designations like "3000gt" (Mitsubishi 3000GT),
# "p1800es" (Volvo P1800 ES) or "1417ak" (a Mercedes truck) are structurally
# indistinguishable from "4 digits + 2 letters". A bare postcode with no street
# or house number is not personal data anyway. Every other pattern -- plate,
# phone, e-mail, IBAN, URL -- still applies to this column.
EXEMPT = {("listings", "model"): {"postcode"}}


def text_columns(conn, table):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})")
            if (r[2] or "").upper() in ("TEXT", "")]


def scan(db, label):
    conn = sqlite3.connect(db)
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")]
    total_hits = 0
    print(f"\n=== {label} ({db}) ===")
    for t in tables:
        cols = text_columns(conn, t)
        if not cols:
            continue
        for col in cols:
            hits = {k: 0 for k in PATTERNS}
            sample = {}
            for (v,) in conn.execute(
                    f"SELECT {col} FROM {t} WHERE {col} IS NOT NULL"):
                if not isinstance(v, str):
                    continue
                for name, rx in PATTERNS.items():
                    if name in EXEMPT.get((t, col), ()):
                        continue
                    m = rx.search(v)
                    if m:
                        hits[name] += 1
                        sample.setdefault(name, m.group(0))
            bad = {k: n for k, n in hits.items() if n}
            if bad:
                for k, n in bad.items():
                    print(f"  ⚠️  {t}.{col:<14} {k:<18} {n:>9,}  bv. {sample[k]!r}")
                total_hits += sum(bad.values())
            else:
                print(f"  ✅ {t}.{col:<14} schoon")
    conn.close()
    return total_hits


if __name__ == "__main__":
    # The source scan takes ~10 min and only serves as before/after evidence;
    # the export scan is the one that gates a release, so it runs by default.
    src_hits = None
    if "--with-source" in sys.argv:
        src_hits = scan(SRC, "BRON (niet publiceren)")
    out_hits = scan(OUT, "EXPORT (te publiceren)")
    if src_hits is not None:
        print(f"\nbron:   {src_hits:,} treffers")
    print(f"export: {out_hits:,} treffers")
    if out_hits:
        print("\n🔴 EXPORT BEVAT PERSOONSGEGEVENS -- niet publiceren.")
        sys.exit(1)
    print("\n✅ Export is schoon op alle gezochte patronen.")
