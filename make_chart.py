"""Render the README's depreciation chart as two themed SVGs.

This one DOES run from the public repo: it reads aggregates/ and needs nothing
else. `python3 make_chart.py` rewrites both SVGs in assets/.

Light and dark are selected, not flipped: each mode uses its own validated steps
from the same three categorical hues, checked against its own surface with
scripts/validate_palette.js (--pairs all, both modes: ALL CHECKS PASS).

Series identity never rests on colour alone -- every line carries a direct label
in muted ink with a coloured swatch beside it, which is also the relief the light
mode's sub-3:1 aqua requires.
"""
import csv
import os

AGG = os.path.join(os.path.dirname(__file__), "aggregates",
                   "depreciation_by_model_year.csv")
OUTDIR = os.path.join(os.path.dirname(__file__), "assets")

SERIES = [("Volkswagen", "golf", "Volkswagen Golf"),
          ("BMW", "3-serie", "BMW 3-serie"),
          ("Ford", "fiesta", "Ford Fiesta")]

THEMES = {
    "light": {"surface": "#fcfcfb", "primary": "#0b0b0b", "secondary": "#52514e",
              "muted": "#898781", "grid": "#e1e0d9", "axis": "#c3c2b7",
              "colors": ["#2a78d6", "#eb6834", "#1baf7a"],
              # diverging pair for the premium chart: blue (up) / red (down)
              "pos": "#2a78d6", "neg": "#e34948"},
    "dark":  {"surface": "#1a1a19", "primary": "#ffffff", "secondary": "#c3c2b7",
              "muted": "#898781", "grid": "#2c2c2a", "axis": "#383835",
              "colors": ["#3987e5", "#d95926", "#199e70"],
              "pos": "#3987e5", "neg": "#e66767"},
}

# feature column -> readable label, for the premium chart
FEATURE_LABELS = {
    "has_panoroof": "Panoramic roof", "has_leather": "Leather",
    "has_camera": "Reversing camera", "has_towbar": "Tow bar",
    "has_carplay": "CarPlay", "has_climate": "Climate control",
    "mentions_first_owner": "“One owner”", "has_navi": "Navigation",
    "has_airco": "Air conditioning", "mentions_timing_belt": "“New timing belt”",
    "mentions_damage": "Damage",
}

W, H = 900, 440
L, R, T, B = 74, 168, 62, 54          # margins; R leaves room for direct labels
Y0, Y1 = 2010, 2024
PMAX = 42000
PLOT_W, PLOT_H = W - L - R, H - T - B


def load():
    rows = list(csv.DictReader(open(AGG)))
    out = {}
    for mk, md, label in SERIES:
        d = {int(r["year"]): int(r["median"]) for r in rows
             if r["make"] == mk and r["model"] == md and Y0 <= int(r["year"]) <= Y1}
        out[label] = [(y, d[y]) for y in range(Y0, Y1 + 1) if y in d]
    return out


def x(year):
    return L + (year - Y0) / (Y1 - Y0) * PLOT_W


def y(price):
    return T + PLOT_H - (price / PMAX) * PLOT_H


def render(mode):
    t = THEMES[mode]
    data = load()
    s = []
    a = s.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
      f'viewBox="0 0 {W} {H}" font-family="system-ui,-apple-system,Segoe UI,sans-serif">')
    a(f'<rect width="{W}" height="{H}" fill="{t["surface"]}"/>')

    # title
    a(f'<text x="{L}" y="28" font-size="17" font-weight="600" '
      f'fill="{t["primary"]}">What a used car asks, by model year</text>')
    a(f'<text x="{L}" y="47" font-size="12.5" fill="{t["secondary"]}">'
      f'Median asking price &#8212; 1.46M adverts, Jul&#8211;Dec 2026</text>')

    # gridlines + y axis (recessive, hairline)
    for p in range(0, PMAX + 1, 10000):
        yy = y(p)
        a(f'<line x1="{L}" y1="{yy:.1f}" x2="{L+PLOT_W}" y2="{yy:.1f}" '
          f'stroke="{t["grid"]}" stroke-width="1"/>')
        a(f'<text x="{L-12}" y="{yy+4:.1f}" font-size="11.5" text-anchor="end" '
          f'fill="{t["muted"]}" font-variant-numeric="tabular-nums">'
          f'&#8364;{p//1000}k</text>')

    # baseline
    a(f'<line x1="{L}" y1="{y(0):.1f}" x2="{L+PLOT_W}" y2="{y(0):.1f}" '
      f'stroke="{t["axis"]}" stroke-width="1"/>')

    # x ticks every 2 years
    for yr in range(Y0, Y1 + 1, 2):
        a(f'<text x="{x(yr):.1f}" y="{y(0)+22:.1f}" font-size="11.5" '
          f'text-anchor="middle" fill="{t["muted"]}" '
          f'font-variant-numeric="tabular-nums">{yr}</text>')

    # series: 2px lines, no markers (15 points each would crowd)
    for i, (label, pts) in enumerate(data.items()):
        col = t["colors"][i]
        d = " ".join(("M" if j == 0 else "L") + f"{x(yr):.1f},{y(p):.1f}"
                     for j, (yr, p) in enumerate(pts))
        a(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2" '
          f'stroke-linejoin="round" stroke-linecap="round"/>')

        # direct label: swatch carries identity, text stays in ink tokens
        lyr, lp = pts[-1]
        ly = y(lp)
        a(f'<rect x="{x(lyr)+10:.1f}" y="{ly-5:.1f}" width="14" height="3" '
          f'rx="1.5" fill="{col}"/>')
        a(f'<text x="{x(lyr)+30:.1f}" y="{ly-1:.1f}" font-size="12.5" '
          f'fill="{t["secondary"]}">{label}</text>')
        a(f'<text x="{x(lyr)+30:.1f}" y="{ly+14:.1f}" font-size="11.5" '
          f'fill="{t["muted"]}" font-variant-numeric="tabular-nums">'
          f'&#8364;{lp:,}</text>')

    a(f'<text x="{L}" y="{H-12}" font-size="11" fill="{t["muted"]}">'
      f'Asking prices, not transaction prices &#183; CC BY-NC 4.0</text>')
    a('</svg>')
    return "\n".join(s)


# --- second chart: what adverts mentioning a feature ask, vs those that don't ---

PREM = os.path.join(os.path.dirname(__file__), "aggregates",
                    "feature_price_difference.csv")
PW = 900
PL, PR, PT = 196, 96, 70               # wide left margin for the feature labels
BAR_H, BAR_GAP = 22, 10
XMAX = 6000
N_FEATURES = 11
# Height is derived, not guessed: the plot floor sits just under the last bar,
# then the tick row, then the footnote. Hardcoding it put the bars 24px past the
# gridlines and the footnote on top of the last bar.
PLOT_BOTTOM = PT + N_FEATURES * (BAR_H + BAR_GAP) - BAR_GAP + 8
PB = 60
PH = PLOT_BOTTOM + PB


def render_premium(mode, year_range="2015-2019"):
    t = THEMES[mode]
    rows = [r for r in csv.DictReader(open(PREM)) if r["year_range"] == year_range]
    rows.sort(key=lambda r: -int(r["median_difference"]))
    plot_w = PW - PL - PR
    mid = PL + plot_w / 2

    def px(v):                       # value -> x, zero at the midline
        return mid + (v / XMAX) * (plot_w / 2)

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{PH}" '
         f'viewBox="0 0 {PW} {PH}" '
         f'font-family="system-ui,-apple-system,Segoe UI,sans-serif">',
         f'<rect width="{PW}" height="{PH}" fill="{t["surface"]}"/>',
         f'<text x="24" y="28" font-size="17" font-weight="600" '
         f'fill="{t["primary"]}">What adverts mentioning a feature ask</text>',
         f'<text x="24" y="47" font-size="12.5" fill="{t["secondary"]}">'
         f'Difference in median asking price vs adverts that don&#8217;t mention it '
         f'&#183; cars built {year_range}</text>']

    # x gridlines every 2k, recessive
    for v in range(-6000, 6001, 2000):
        x = px(v)
        s.append(f'<line x1="{x:.1f}" y1="{PT-6}" x2="{x:.1f}" y2="{PLOT_BOTTOM}" '
                 f'stroke="{t["grid"] if v else t["axis"]}" stroke-width="1"/>')
        s.append(f'<text x="{x:.1f}" y="{PLOT_BOTTOM+20}" font-size="11" '
                 f'text-anchor="middle" fill="{t["muted"]}" '
                 f'font-variant-numeric="tabular-nums">'
                 f'{"+" if v > 0 else ""}{v//1000 if v else 0}k</text>')

    y = PT
    for r in rows:
        v = int(r["median_difference"])
        label = FEATURE_LABELS.get(r["feature"], r["feature"])
        col = t["pos"] if v >= 0 else t["neg"]
        x0, x1 = (mid, px(v)) if v >= 0 else (px(v), mid)
        w = max(abs(x1 - x0), 1.2)
        # 4px rounded data-end, square against the zero baseline
        s.append(f'<rect x="{x0:.1f}" y="{y}" width="{w:.1f}" height="{BAR_H}" '
                 f'rx="4" fill="{col}"/>')
        if v >= 0:
            s.append(f'<rect x="{x0:.1f}" y="{y}" width="{min(5, w):.1f}" '
                     f'height="{BAR_H}" fill="{col}"/>')
        else:
            s.append(f'<rect x="{max(x1-5, x0):.1f}" y="{y}" '
                     f'width="{min(5, w):.1f}" height="{BAR_H}" fill="{col}"/>')
        # feature name in ink, right-aligned into the left gutter
        s.append(f'<text x="{PL-14}" y="{y+BAR_H/2+4.5}" font-size="12.5" '
                 f'text-anchor="end" fill="{t["secondary"]}">{label}</text>')
        # value at the far end of its own bar
        vx = x1 + 8 if v >= 0 else x0 - 8
        s.append(f'<text x="{vx:.1f}" y="{y+BAR_H/2+4.5}" font-size="12" '
                 f'text-anchor="{"start" if v >= 0 else "end"}" '
                 f'fill="{t["secondary"]}" font-variant-numeric="tabular-nums">'
                 f'{"+" if v > 0 else "&#8722;"}&#8364;{abs(v):,}</text>')
        y += BAR_H + BAR_GAP

    s.append(f'<text x="24" y="{PH-10}" font-size="11" fill="{t["muted"]}">'
             f'Mentions, not fitment &#8212; cheap cars advertise air conditioning, '
             f'expensive ones list climate control</text>')
    s.append('</svg>')
    return "\n".join(s)


# --- third chart: one model's price across age AND mileage, as a heatmap ---

MATRIX = os.path.join(os.path.dirname(__file__), "aggregates",
                      "price_by_model_year_mileage.csv")

# Sequential ramp: one hue, light -> dark (palette.md, blue 100..700). A
# sequential scale is the right encoding here because the value is a magnitude,
# not an identity -- so no categorical hues, and no rainbow.
RAMP = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7",
        "#3987e5", "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281",
        "#0d366b"]
BUCKETS = ["0k-25k", "25k-50k", "50k-75k", "75k-100k", "100k-125k",
           "125k-150k", "150k-175k", "175k-200k", "200k-225k"]
HMIN, HMAX = 4000, 40000
CELL_W, CELL_H, CELL_GAP = 68, 26, 2
HL, HT = 60, 96


def ramp_colour(v):
    f = (v - HMIN) / (HMAX - HMIN)
    return RAMP[max(0, min(len(RAMP) - 1, int(f * (len(RAMP) - 1) + 0.5)))]


def _rel_lum(hexcol):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def ink_for(bg):
    """Pick whichever of black/white actually contrasts better on this cell.

    A hardcoded flip index got this wrong: white on ramp step 5 measures 2.99:1,
    below the 3:1 floor. Computing it keeps every cell legible and survives any
    change to the ramp.
    """
    lb = _rel_lum(bg)
    black = (lb + 0.05) / 0.05
    white = 1.05 / (lb + 0.05)
    return "#0b0b0b" if black >= white else "#ffffff"


def render_matrix(mode, make="Volkswagen", model="golf", label="Volkswagen Golf"):
    t = THEMES[mode]
    rows = [r for r in csv.DictReader(open(MATRIX))
            if r["make"] == make and r["model"] == model]
    grid = {(int(r["year"]), r["mileage_bucket_km"]): int(r["median"]) for r in rows}
    years = sorted({y for y, _ in grid}, reverse=True)[:13]

    w = HL + len(BUCKETS) * (CELL_W + CELL_GAP) + 26
    h = HT + len(years) * (CELL_H + CELL_GAP) + 74
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
         f'viewBox="0 0 {w} {h}" '
         f'font-family="system-ui,-apple-system,Segoe UI,sans-serif">',
         f'<rect width="{w}" height="{h}" fill="{t["surface"]}"/>',
         f'<text x="24" y="30" font-size="17" font-weight="600" '
         f'fill="{t["primary"]}">{label}: what age and mileage each cost</text>',
         f'<text x="24" y="49" font-size="12.5" fill="{t["secondary"]}">'
         f'Median asking price, &#8364;000s &#183; every cell is 20+ adverts</text>']

    # column headers
    for j, b in enumerate(BUCKETS):
        cx = HL + j * (CELL_W + CELL_GAP) + CELL_W / 2
        s.append(f'<text x="{cx:.1f}" y="{HT-9}" font-size="11" '
                 f'text-anchor="middle" fill="{t["muted"]}" '
                 f'font-variant-numeric="tabular-nums">'
                 f'{b.replace("k-", "&#8211;")}</text>')

    for i, yr in enumerate(years):
        cy = HT + i * (CELL_H + CELL_GAP)
        s.append(f'<text x="{HL-12}" y="{cy+CELL_H/2+4:.1f}" font-size="11.5" '
                 f'text-anchor="end" fill="{t["secondary"]}" '
                 f'font-variant-numeric="tabular-nums">{yr}</text>')
        for j, b in enumerate(BUCKETS):
            cx = HL + j * (CELL_W + CELL_GAP)
            v = grid.get((yr, b))
            if v is None:
                s.append(f'<rect x="{cx}" y="{cy}" width="{CELL_W}" '
                         f'height="{CELL_H}" rx="3" fill="none" '
                         f'stroke="{t["grid"]}" stroke-width="1"/>')
                continue
            col = ramp_colour(v)
            s.append(f'<rect x="{cx}" y="{cy}" width="{CELL_W}" height="{CELL_H}" '
                     f'rx="3" fill="{col}"/>')
            # ink flips with the cell so the value stays legible on both ends
            ink = ink_for(col)
            s.append(f'<text x="{cx+CELL_W/2:.1f}" y="{cy+CELL_H/2+4:.1f}" '
                     f'font-size="11.5" text-anchor="middle" fill="{ink}" '
                     f'font-variant-numeric="tabular-nums">{v/1000:.1f}</text>')

    # legend: the ramp as a strip, low -> high
    ly = HT + len(years) * (CELL_H + CELL_GAP) + 22
    s.append(f'<text x="{HL-12}" y="{ly+11}" font-size="11" text-anchor="end" '
             f'fill="{t["muted"]}">&#8364;4k</text>')
    for k, c in enumerate(RAMP):
        s.append(f'<rect x="{HL + k*22}" y="{ly}" width="20" height="10" '
                 f'rx="2" fill="{c}"/>')
    s.append(f'<text x="{HL + len(RAMP)*22 + 4}" y="{ly+11}" font-size="11" '
             f'fill="{t["muted"]}">&#8364;40k</text>')
    s.append(f'<text x="24" y="{h-14}" font-size="11" fill="{t["muted"]}">'
             f'Empty cell = fewer than 20 adverts &#183; asking prices, '
             f'not transaction prices</text>')
    s.append('</svg>')
    return "\n".join(s)


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    for mode in THEMES:
        for name, fn in (("depreciation", render), ("feature-premium", render_premium),
                         ("golf-matrix", render_matrix)):
            p = os.path.join(OUTDIR, f"{name}-{mode}.svg")
            open(p, "w").write(fn(mode))
            print(f"  {p}  ({os.path.getsize(p):,} bytes)")
