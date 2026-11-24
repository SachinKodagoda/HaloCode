"""Figma-importable SVG glyph sheets + an HTML specimen for Halo Code.

Run:  .venv/bin/python -I specimen.py
Figma: drag any dist/figma/*.svg onto the canvas -> every glyph becomes a vector layer.
"""
import html
import unicodedata
from pathlib import Path

from fontTools.agl import toUnicode
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
OUT = DIST / "figma"
STYLES = ["Light", "Regular", "Retina", "Medium", "SemiBold", "Bold"]
WEIGHT_NUM = {"Light": 300, "Regular": 400, "Retina": 450, "Medium": 500, "SemiBold": 600, "Bold": 700}
COLS = 16
CELL_W, CELL_H = 120, 160
GLYPH_SIZE = 72
INK, MUTED, LINE = "#1a1a1a", "#8a8a8a", "#e4e4e4"
SYMBOL_BLOCKS = [  # (title, first, last) for the terminal-symbols sheet
    ("Powerline + extras", 0xE0A0, 0xE0D7),
    ("Box drawing", 0x2500, 0x257F),
    ("Block elements", 0x2580, 0x259F),
    ("Seti-UI + custom", 0xE5FA, 0xE6B7),
    ("Devicons", 0xE700, 0xE8EF),
    ("Codicons", 0xEA60, 0xEC1E),
    ("Octicons", 0xF400, 0xF533),
    ("Font Logos", 0xF300, 0xF381),
    ("Pomicons", 0xE000, 0xE00A),
    ("Weather", 0xE300, 0xE3E3),
    ("Font Awesome", 0xED00, 0xF2FF),
    ("Material Design", 0xF0001, 0xF1AF0),
]
MONOLISA_FEATURES = [
    ("calt", "Contextual alternatives", "0xFF  :+:  1920x1080"),
    ("liga", "Whitespace ligatures", "____  __init__"),
    ("dlig", "Coding ligatures", "-> => == != <= >= :: ... || ?? |> www"),
    ("cv01", "Markdown headings", "## ### ####"),
    ("cv02", "Less, slash, greater", "</ /> </>"),
    ("cv03", "Less, bar, greater", "<| |> <|> <|| ||>"),
    ("cv04", "Less, hyphen, greater", "<- -> <-> <-- -->"),
    ("cv05", "Less, equal, greater", "<= >= <=> <>"),
    ("cv06", "Alt >= <= liga 1", "<= >="),
    ("cv07", "Alt >= <= liga 2", "<= >="),
    ("cv08", "Arrows", "=> ==> ~> *> $> +> |->"),
    ("cv09", "Equal combinations", "== === != !== =/= := ^= ?="),
    ("cv10", "Alt .= ..= ligatures", ".= ..="),
    ("cv11", "Tilde combinations", "~~ ~> ~- -~ ~@ <~ <~~"),
    ("cv12", "Ampersand combinations", "&& &&&"),
    ("zero", "Slashed zero", "0 100 0x00"),
    ("ss02", "Alt i r", "print(iris) error ring"),
    ("ss03", "Alt g 1", "go get debug"),
    ("ss04", "Alt g 2", "go get debug"),
    ("ss05", "Alt @", "@decorator me@host"),
    ("ss06", "Traditional @", "@decorator me@host"),
    ("ss07", "Traditional *", "a * b /* */"),
    ("ss08", "Alt $", "$HOME $1 <$>"),
    ("ss09", "Alt &", "a & b && c"),
    ("ss10", "Alt ()", "fn(a, (b))"),
    ("ss11", "Alt {}", "{ key: {} }"),
    ("ss12", "Thin double backslash", r'"\\n" C:\\dir'),
    ("ss13", "Hexadecimal x", "0xFF 0x1f"),
    ("ss14", "Alt seven", "7 77 1970"),
    ("ss15", "Plain zero", "0 100 0x00"),
    ("cv27", "Broken bar", "a | b"),
    ("cv31", "Fl Tl fi fj ligatures", "Fl Tl fi fj"),
    ("frac", "Fractions", "1/2 3/4 15/16"),
    ("onum", "Old-style numbers", "0123456789"),
]
EDITOR_FEATURES = "'calt', 'liga', 'dlig', 'cv01', 'cv02', 'cv03', 'cv04', 'cv05', 'cv08', 'cv09', 'cv11', 'cv12'"


def ps_names():
    for s in STYLES:
        yield s, f"HaloCode-{s}"
        yield s + " Italic", f"HaloCode-{'' if s == 'Regular' else s}Italic"


def glyph_path(gs, gname):
    pen = SVGPathPen(gs)
    gs[gname].draw(pen)
    return pen.getCommands()


def cell(gs, gname, upm, asc, label, sub, x, y, adv):
    s = GLYPH_SIZE / upm
    gx = x + (CELL_W - adv * s) / 2
    base = y + 24 + asc * s
    return (
        f'<g id="{html.escape(gname)}">'
        f'<rect x="{x}" y="{y}" width="{CELL_W}" height="{CELL_H}" fill="none" stroke="{LINE}"/>'
        f'<path transform="translate({gx:.1f} {base:.1f}) scale({s:.5f} {-s:.5f})" d="{glyph_path(gs, gname)}" fill="{INK}"/>'
        f'<text x="{x + 6}" y="{y + CELL_H - 22}" font-family="Inter, Helvetica, Arial" font-size="11" fill="{INK}">{html.escape(label)}</text>'
        f'<text x="{x + 6}" y="{y + CELL_H - 8}" font-family="Inter, Helvetica, Arial" font-size="9" fill="{MUTED}">{html.escape(sub)}</text>'
        "</g>"
    )


def ligature_sequences(font):
    seqs = {}
    for g in font.getGlyphOrder():
        if not g.endswith(".liga"):
            continue
        parts = g[: -len(".liga")].split("_")
        chars = "".join(toUnicode(p) for p in parts)
        if chars and len(chars) == len(parts):
            seqs[g] = chars
    return seqs


def sheet(title, sections, font, path):
    """sections: list of (heading or None, [(gname, label, sub), ...])."""
    gs = font.getGlyphSet()
    upm, asc = font["head"].unitsPerEm, font["hhea"].ascent
    y = 120
    body = []
    total = 0
    for heading, entries in sections:
        if heading:
            y += 24
            body.append(f'<text x="40" y="{y}" font-family="Inter, Helvetica, Arial" font-size="18" font-weight="600" fill="{INK}">{html.escape(heading)} · {len(entries)}</text>')
            y += 16
        for i, (gname, label, sub) in enumerate(entries):
            body.append(cell(gs, gname, upm, asc, label, sub, 40 + (i % COLS) * CELL_W, y + (i // COLS) * CELL_H, font["hmtx"][gname][0]))
        y += ((len(entries) + COLS - 1) // COLS) * CELL_H + 16
        total += len(entries)
    width, height = COLS * CELL_W + 80, y + 40
    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="40" y="64" font-family="Inter, Helvetica, Arial" font-size="32" font-weight="600" fill="{INK}">{html.escape(title)}</text>',
        f'<text x="40" y="92" font-family="Inter, Helvetica, Arial" font-size="13" fill="{MUTED}">{total} glyphs · Halo Code · SIL OFL 1.1 (symbols: Nerd Fonts, MIT)</text>',
    ]
    path.write_text("".join(head + body + ["</svg>"]), encoding="utf-8")


def text_entries(font):
    cmap = font.getBestCmap()
    out = []
    for cp in sorted(cmap):
        if cp >= 0xE000 and (cp <= 0xF8FF or cp >= 0xF0000):
            continue
        if unicodedata.category(chr(cp)) in ("Cc", "Cf", "Zs", "Zl", "Zp", "Mn"):
            continue
        out.append((cmap[cp], chr(cp), f"U+{cp:04X}"))
    return out


def symbol_sections(font, limit_icons=256):
    cmap = font.getBestCmap()
    sections = []
    for title, lo, hi in SYMBOL_BLOCKS:
        cps = [cp for cp in range(lo, hi + 1) if cp in cmap]
        if lo >= 0xE300 and lo not in (0xE0A0,) and len(cps) > limit_icons:
            title = f"{title} (first {limit_icons} of {len(cps)})"
            cps = cps[:limit_icons]
        sections.append((title, [(cmap[cp], chr(cp), f"U+{cp:04X}") for cp in cps]))
    return sections


def alternates_sections(font):
    """Every glyph reachable through a cvNN / ssNN feature, grouped by feature."""
    gsub = font["GSUB"].table
    sections = []
    for fr in gsub.FeatureList.FeatureRecord:
        tag = fr.FeatureTag
        if not (tag.startswith("ss") or tag.startswith("cv")):
            continue
        entries = []
        for li in fr.Feature.LookupListIndex:
            for st in gsub.LookupList.Lookup[li].SubTable:
                st = getattr(st, "ExtSubTable", st)
                for src, dst in getattr(st, "mapping", {}).items():
                    if isinstance(dst, str) and len(entries) < 32:
                        entries.append((dst, src.split(".")[0], dst))
        if entries:
            sections.append((f"{tag}", entries))
    return sections


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for style, ps in ps_names():
        font = TTFont(DIST / "ttf" / f"{ps}.ttf")
        sheet(f"Halo Code {style} — character set", [(None, text_entries(font))], font, OUT / f"{ps}-glyphs.svg")
        if style in ("Regular", "Regular Italic"):
            ligs = ligature_sequences(font)
            entries = [(g, s, g.replace(".liga", "")[:18]) for g, s in sorted(ligs.items(), key=lambda kv: kv[1])]
            sheet(f"Halo Code {style} — ligatures", [(None, entries)], font, OUT / f"{ps}-ligatures.svg")
            sheet(f"Halo Code {style} — stylistic sets & character variants", alternates_sections(font), font, OUT / f"{ps}-alternates.svg")
        if style == "Regular":
            sheet("Halo Code — terminal symbols", symbol_sections(font), font, OUT / "HaloCode-terminal-symbols.svg")
        print("sheets", ps)
    write_html()


def write_html():
    faces = "".join(
        f"@font-face{{font-family:'Halo Code';src:url('woff2/{ps}.woff2') format('woff2');"
        f"font-weight:{WEIGHT_NUM[style.split()[0]]};font-style:{'italic' if 'Italic' in style else 'normal'};}}"
        for style, ps in ps_names()
    )
    code = """const fetchBalance = async (userId: string): Promise<number> => {
  // coding ligatures: -> => == === != !== <= >= && || ?? |> <| :: ...
  if (userId === null || userId !== "") return 0x1F;
  const rows = await db.query(`SELECT * FROM tx WHERE id = ${userId}`);
  return rows.reduce((sum, r) => sum + r.amount, 0) >>= 2;
};"""
    rows = "".join(
        f'<div class="feat"><code>{tag}</code><span>{html.escape(label)}</span>'
        f'<div class="pair"><div class="s" style="font-feature-settings:\'dlig\' 0,\'calt\' 0">{html.escape(sample)}</div>'
        f'<div class="s" style="font-feature-settings:{"" if tag in ("calt","liga","dlig") else chr(39)+"dlig"+chr(39)+","}\'{tag}\'">{html.escape(sample)}</div></div></div>'
        for tag, label, sample in MONOLISA_FEATURES
    )
    pl = "\ue0b6\ue0b0 \ue0b2\ue0b4 \ue0b8\ue0bc \ue0c0\ue0c2 \ue0c6\ue0c4 \ue0cc\ue0ce \ue0d2\ue0d4"
    prompt = (
        '<span class="seg a">\ue711 duminda </span><span class="sep a2">\ue0b0</span>'
        '<span class="seg b">\uf07c ~/Desktop/money-app </span><span class="sep b2">\ue0b0</span>'
        '<span class="seg c">\ue725 main \uf00c </span><span class="sep c2">\ue0b0</span> '
        '<span style="color:var(--acc)">\ue718 v24 \ue628 5.9 \ue7a8 1.83</span>'
    )
    icons = "\uf09b \ue702 \ue7a8 \ue718 \ue628 \ue73c \ue7c5 \uf1d3 \uf015 \uf07b \uf013 \uf0e7 \uf121 \uf487 \uea6c \U000f0219 \U000f0335 \U000f08c7 \U000f0a1e"
    box = "┌──────┬──────┐\n│ halo │ code │\n├──────┼──────┤\n│ ░▒▓█ │ ▁▃▅▇ │\n└──────┴──────┘"
    doc = f"""<!doctype html><meta charset="utf-8"><title>Halo Code Specimen</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>{faces}
:root{{--bg:#fbfaf7;--fg:#1a1a1a;--mute:#8a8a8a;--line:#e4e2dc;--acc:#4b6bfb;--p1:#4b6bfb;--p2:#2b9a66;--p3:#c4512b;--on:#fff}}
@media (prefers-color-scheme:dark){{:root{{--bg:#141414;--fg:#ececec;--mute:#8d8d8d;--line:#2a2a2a;--acc:#8aa0ff}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 'Halo Code',monospace;padding:40px 16px;font-feature-settings:{EDITOR_FEATURES}}}
main{{max-width:1080px;margin:auto}} h1{{font-size:64px;margin:0;font-weight:600}}
h2{{font-size:14px;text-transform:uppercase;letter-spacing:.12em;color:var(--mute);margin:56px 0 16px;font-weight:500}}
pre{{font:inherit;font-size:18px;line-height:1.6;border:1px solid var(--line);border-radius:12px;padding:24px;overflow:auto;margin:0}}
.feat{{display:grid;grid-template-columns:64px 220px 1fr;gap:12px;align-items:center;border-bottom:1px solid var(--line);padding:8px 0}}
.feat code{{font:inherit;color:var(--acc)}} .feat span{{color:var(--mute);font-size:13px}}
.pair{{display:grid;grid-template-columns:1fr 1fr;gap:12px}} .s{{font-size:20px;white-space:pre}} .pair .s:first-child{{color:var(--mute)}}
.row{{display:grid;grid-template-columns:150px 1fr;gap:16px;align-items:baseline;border-bottom:1px solid var(--line);padding:10px 0}}
.row span{{color:var(--mute);font-size:13px}} .big{{font-size:28px}}
.term{{background:#101114;color:#e8e8e8;border-color:#26272b;font-size:20px;white-space:pre}}
.seg{{padding:2px 0}} .a{{background:var(--p1);color:var(--on)}} .a2{{color:var(--p1);background:var(--p2)}}
.b{{background:var(--p2);color:var(--on)}} .b2{{color:var(--p2);background:var(--p3)}} .c{{background:var(--p3);color:var(--on)}} .c2{{color:var(--p3)}}
@media (max-width:720px){{h1{{font-size:40px}}.feat{{grid-template-columns:56px 1fr}}.pair{{grid-column:1/-1}}.row{{grid-template-columns:1fr}}}}
</style>
<main>
<h1>Halo Code</h1>
<p style="color:var(--mute)">Fira Code · MonoLisa-style features · script italics · Nerd Font symbols · SIL OFL 1.1</p>
<h2>Code — editor settings: {html.escape(EDITOR_FEATURES)}</h2>
<pre>{html.escape(code)}</pre>
<h2>Script italics</h2>
<pre style="font-size:24px;font-style:italic;color:var(--mute)">// const handleSubmit = async function (event) {{ return value; }}</pre>
<div class="row"><span>ss16 plain oblique</span><div class="big" style="font-style:italic;font-feature-settings:'ss16'">// const handleSubmit = async function</div></div>
<h2>Features · off → on</h2>
{rows}
<h2>Terminal symbols</h2>
<pre class="term">{prompt}

{pl}

{icons}

{box}</pre>
<h2>Weights</h2>
{''.join(f'<div class="row"><span>{w}</span><div class="big" style="font-weight:{n}">Sphinx of black quartz -> judge != vow</div></div><div class="row"><span>{w} Italic</span><div class="big" style="font-weight:{n};font-style:italic">Sphinx of black quartz -> judge != vow</div></div>' for w, n in WEIGHT_NUM.items())}
</main>"""
    (DIST / "specimen.html").write_text(doc, encoding="utf-8")


if __name__ == "__main__":
    main()
