#!/usr/bin/env python3
"""Draw docs/figures/schema.svg: how the two knowledge graphs hang on the
ontology. Every box and arrow label is a label in hto.owl (the test checks it),
so the figure cannot drift from the ontology unnoticed."""
from __future__ import annotations
import pathlib, sys
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H, BW, BH = 980, 480, 210, 44

# name: (x, y, kind) — kind picks the fill: claim, ontology term, imported term
NODES = {
    "receptor activation claim": (385, 40, "claim"),
    "tastant taste claim": (385, 170, "claim"),
    "group result claim": (385, 300, "claim"),
    "chemical entity": (30, 170, "imported"),
    "taste receptor gene": (740, 40, "term"),
    "perceptual taste quality": (740, 170, "term"),
    "taster group": (740, 300, "term"),
    "TAS2R38 diplotype": (740, 410, "term"),
    "published study report": (385, 410, "term"),
    "evidence type": (30, 300, "term"),
}
EDGES = [
    ("receptor activation claim", "chemical entity", "claim compound"),
    ("receptor activation claim", "taste receptor gene", "claim receptor"),
    ("tastant taste claim", "chemical entity", "claim compound"),
    ("tastant taste claim", "perceptual taste quality", "claim quality"),
    ("perceptual taste quality", "taste receptor gene", "detected by receptor"),
    ("group result claim", "chemical entity", "claim compound"),
    ("group result claim", "perceptual taste quality", "claim quality"),
    ("group result claim", "taster group", "reported for group"),
    ("group result claim", "published study report", "reported in study"),
    ("group result claim", "evidence type", "has evidence type"),
    ("taster group", "TAS2R38 diplotype", "group defined by diplotype"),
]
FILL = {"claim": "#fdf1d6", "term": "#e3eefb", "imported": "#eeeeee"}


def centre(name):
    x, y, _ = NODES[name]
    return x + BW / 2, y + BH / 2


def clip(a, b):
    """Point where the segment from centre a to centre b leaves a's box."""
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    tx = (BW / 2) / abs(dx) if dx else float("inf")
    ty = (BH / 2) / abs(dy) if dy else float("inf")
    t = min(tx, ty)
    return ax + dx * t, ay + dy * t


def draw() -> str:
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'font-family="Helvetica, Arial, sans-serif" font-size="13">',
           '<title>Human Taste Ontology: how the knowledge graphs use the ontology</title>',
           '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
           'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#444"/></marker></defs>',
           f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    for src, dst, label in EDGES:
        a, b = centre(src), centre(dst)
        (x1, y1), (x2, y2) = clip(a, b), clip(b, a)
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#444" '
                   'stroke-width="1.2" marker-end="url(#arrow)"/>')
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        w = 7 * len(label) + 8
        out.append(f'<rect x="{mx - w / 2:.1f}" y="{my - 10:.1f}" width="{w}" height="18" fill="#ffffff"/>')
        out.append(f'<text x="{mx:.1f}" y="{my + 4:.1f}" text-anchor="middle" font-size="11.5" font-style="italic" '
                   f'fill="#333" data-term="{escape(label)}">{escape(label)}</text>')
    for name, (x, y, kind) in NODES.items():
        out.append(f'<rect x="{x}" y="{y}" width="{BW}" height="{BH}" rx="6" fill="{FILL[kind]}" stroke="#444"/>')
        out.append(f'<text x="{x + BW / 2}" y="{y + BH / 2 + 5}" text-anchor="middle" '
                   f'data-term="{escape(name)}">{escape(name)}</text>')
    lx, ly = 30, 420
    for i, (kind, text) in enumerate((("claim", "claim class (one node per sourced statement)"),
                                      ("term", "HTO class"), ("imported", "imported class (ChEBI)"))):
        out.append(f'<rect x="{lx}" y="{ly + i * 20 - 11}" width="16" height="13" fill="{FILL[kind]}" stroke="#444"/>')
        out.append(f'<text x="{lx + 24}" y="{ly + i * 20}" font-size="11.5">{escape(text)}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    target = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "figures" / "schema.svg"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(draw())
    print(f"wrote {target}")
