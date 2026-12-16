"""Render the README's depreciation chart as two themed SVGs.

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
              "colors": ["#2a78d6", "#eb6834", "#1baf7a"]},
    "dark":  {"surface": "#1a1a19", "primary": "#ffffff", "secondary": "#c3c2b7",
              "muted": "#898781", "grid": "#2c2c2a", "axis": "#383835",
              "colors": ["#3987e5", "#d95926", "#199e70"]},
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
      f'fill="{t["primary"]}">Wat een tweedehands auto vraagt, per bouwjaar</text>')
    a(f'<text x="{L}" y="47" font-size="12.5" fill="{t["secondary"]}">'
      f'Mediaan vraagprijs &#8212; 1,46 mln advertenties, jul&#8211;dec 2026</text>')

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
          f'&#8364;{lp:,}'.replace(",", ".") + '</text>')

    a(f'<text x="{L}" y="{H-12}" font-size="11" fill="{t["muted"]}">'
      f'Vraagprijzen, geen transactieprijzen &#183; CC BY-NC 4.0</text>')
    a('</svg>')
    return "\n".join(s)


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    for mode in THEMES:
        p = os.path.join(OUTDIR, f"depreciation-{mode}.svg")
        open(p, "w").write(render(mode))
        print(f"  {p}  ({os.path.getsize(p):,} bytes)")
