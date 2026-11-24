"""Build Halo Code.

Fira Code base, MonoLisa-compatible OpenType feature tags (calt, liga, dlig, cv01-cv12,
ss02-ss15, zero), script italics from Victor Mono's cursive lowercase, and the
Nerd Fonts symbol set for terminals.

Sources (all permissive): Fira Code + Victor Mono (SIL OFL 1.1, no Reserved Font Names),
Nerd Fonts Symbols Only (MIT; icon sets under their own MIT/OFL/Apache/CC-BY licenses).

Run:  .venv/bin/python -I build.py
"""
import math
import re
import unicodedata
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.perimeterPen import PerimeterPen
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.roundingPen import RoundingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables import ttProgram

ROOT = Path(__file__).parent
FIRA = ROOT / "src/fira/ttf"
VICTOR = ROOT / "src/victor/TTF"
NERD = ROOT / "src/nerd/SymbolsNerdFontMono-Regular.ttf"
RADON = ROOT / "src/monaspace/Static Fonts/Monaspace Radon"  # OFL 1.1 (c) GitHub; italic capitals
DIST = ROOT / "dist"
FAMILY, PS_FAMILY, VERSION = "Halo Code", "HaloCode", "1.100"
ANGLE = 12.0
TAN = math.tan(math.radians(ANGLE))
WEIGHTS = {"Light": 300, "Regular": 400, "Retina": 450, "Medium": 500, "SemiBold": 600, "Bold": 700}
ITALIC_WEIGHT_RATIO = 0.92
ICON_SCALE = 1.3  # Nerd icon size in cells (was 0.92, which looked tiny next to text)

COPYRIGHT_FIRA = "Copyright 2014-2021 The Fira Code Project Authors (https://github.com/tonsky/FiraCode)"
COPYRIGHT_VICTOR = "Copyright (c) 2024, Rune Bjornerås (https://github.com/rubjo/victor-mono)"
COPYRIGHT_NERD = "Nerd Fonts symbols (c) Ryan L McIntyre and contributors (https://github.com/ryanoasis/nerd-fonts)"

# Glyphs that must never be slanted in the italics: they have to tile across cells.
UPRIGHT_RANGES = [(0x2500, 0x259F), (0x2800, 0x28FF), (0xE000, 0xF8FF), (0xF0000, 0x10FFFF), (0x1FB00, 0x1FBFF)]

# ---------------------------------------------------------------- feature map (MonoLisa tags)

# MonoLisa tag -> Fira Code feature(s) whose lookups provide it
FROM_FIRA = {
    "ss02": ["ss01", "cv03"],  # alt i r
    "ss03": ["cv02"],  # alt g 1
    "ss06": ["ss05"],  # traditional @ (Fira's round alternate)
    "ss07": ["cv15"],  # traditional *
    "ss08": ["ss04"],  # alt $
    "ss09": ["ss03"],  # alt &
    "ss10": ["cv31"],  # alt ()
    "ss11": ["cv29"],  # alt {}
    "ss12": ["ss06"],  # thin double backslash
    "ss15": ["cv11"],  # plain zero
    "cv06": ["ss02"],  # alt <= >= ligatures 1
    "cv07": ["cv20", "cv23"],  # alt <= >= ligatures 2
    "cv10": ["cv32"],  # .= ..= ligatures
    # Fira Code extras that have no MonoLisa slot, renumbered so nothing is lost
    "cv13": ["cv01"],  # a single-storey
    "cv14": ["cv04"], "cv15": ["cv05"], "cv16": ["cv06"],  # i variants
    "cv17": ["cv07"], "cv18": ["cv08"], "cv19": ["cv09"], "cv20": ["cv10"],  # l variants
    "cv21": ["cv12"], "cv22": ["cv13"],  # 0 variants
    "cv23": ["cv14"],  # 3 flat top
    "cv24": ["cv16"],  # * math
    "cv25": ["cv17"],  # ~ alt
    "cv26": ["cv18"],  # % alt
    "cv27": ["cv30"],  # | alt
    "cv28": ["ss07"],  # =~ !~
    "cv29": ["ss08"],  # spaced == === != !==
    "cv30": ["ss09"],  # >>= <<= ||= |=
    "cv31": ["ss10"],  # Fl Tl fi fj
    "cv32": ["cv21"], "cv33": ["cv22"],  # =< variants
    "cv34": ["cv24"],  # /=
    "cv35": ["cv25"],  # .-
    "cv36": ["cv26"],  # :-
    "cv37": ["cv27"],  # []
    "cv38": ["cv28"],  # {. .}
}

FEATURE_NAMES = {
    "dlig": None, "liga": None,
    "cv01": "Markdown headings", "cv02": "Less, slash, greater", "cv03": "Less, bar, greater",
    "cv04": "Less, hyphen, greater", "cv05": "Less, equal, greater", "cv06": "Alt >= <= liga 1",
    "cv07": "Alt >= <= liga 2", "cv08": "Arrows", "cv09": "Equal combinations", "cv10": "Alt .= ..= ligatures",
    "cv11": "Tilde combinations", "cv12": "Ampersand combinations",
    "ss02": "Alt i r", "ss03": "Alt g 1", "ss04": "Alt g 2", "ss05": "Alt @", "ss06": "Traditional @",
    "ss07": "Traditional *", "ss08": "Alt $", "ss09": "Alt &", "ss10": "Alt ()", "ss11": "Alt {}", "ss12": "Thin double backslash",
    "ss13": "Hexadecimal x", "ss14": "Alt seven", "ss15": "Plain zero",
    "ss16": "Italic without script",
    "cv13": "Single-storey a", "cv14": "i variant 2", "cv15": "i variant 3", "cv16": "i variant 4",
    "cv17": "l variant 1", "cv18": "l variant 2", "cv19": "l variant 3", "cv20": "l variant 4",
    "cv21": "Dotted zero", "cv22": "Slashed narrow zero", "cv23": "Flat-top 3", "cv24": "Math asterisk",
    "cv25": "Alt tilde", "cv26": "Alt percent", "cv27": "Broken bar", "cv28": "=~ !~ ligatures",
    "cv29": "Spaced equality ligatures", "cv30": ">>= <<= ligatures", "cv31": "Fl Tl fi fj ligatures",
    "cv32": "=< variant 1", "cv33": "=< variant 2", "cv34": "/= ligature", "cv35": ".- ligature",
    "cv36": ":- ligature", "cv37": "[] ligature", "cv38": "{. .} ligatures",
}


# ---------------------------------------------------------------- helpers

def thickness(glyphset, gname="o", scale=1.0):
    a, p = AreaPen(glyphset), PerimeterPen(glyphset)
    glyphset[gname].draw(a)
    glyphset[gname].draw(p)
    return abs(2 * a.value / p.value) * scale


def record(glyphset, gname):
    pen = DecomposingRecordingPen(glyphset)
    glyphset[gname].draw(pen)
    return pen.value


def compatible(a, b):
    return len(a) == len(b) and all(x[0] == y[0] and len(x[1]) == len(y[1]) for x, y in zip(a, b))


def lerp(a, b, t):
    def mix(p, q):
        return None if p is None else (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)

    return [(op, tuple(mix(p, q) for p, q in zip(pa, pb))) for (op, pa), (_, pb) in zip(a, b)]


def to_ttglyph(recording, transform=Transform()):
    tt = TTGlyphPen(None)
    pen = TransformPen(tt, transform)
    for op, args in recording:
        getattr(pen, op)(*args)
    return tt.glyph()


def cubic_to_ttglyph(recording, transform=Transform()):
    """CFF (cubic, counter-clockwise) outlines -> TrueType quadratic, clockwise."""
    from fontTools.pens.cu2quPen import Cu2QuPen

    tt = TTGlyphPen(None)
    pen = TransformPen(Cu2QuPen(tt, max_err=1.0, reverse_direction=True), transform)
    for op, args in recording:
        getattr(pen, op)(*args)
    return tt.glyph()


def set_glyph(font, gname, ttglyph, advance):
    glyf = font["glyf"]
    glyf[gname] = ttglyph
    ttglyph.recalcBounds(glyf)
    lsb = ttglyph.xMin if ttglyph.numberOfContours else 0
    font["hmtx"][gname] = (advance, lsb)


def add_glyph(font, gname, ttglyph, advance, glyph_class=1):
    order = font.getGlyphOrder()
    if gname not in font["glyf"].glyphs:
        order.append(gname)
        font.setGlyphOrder(order)
        font["glyf"].glyphOrder = order
    set_glyph(font, gname, ttglyph, advance)
    gdef = font["GDEF"].table if "GDEF" in font else None
    if gdef and gdef.GlyphClassDef:
        gdef.GlyphClassDef.classDefs[gname] = glyph_class


def strip_hinting(font):
    for tag in ("fpgm", "prep", "cvt ", "hdmx", "LTSH", "VDMX"):
        if tag in font:
            del font[tag]
    glyf = font["glyf"]
    for g in glyf.glyphs.values():
        g.expand(glyf)
        if hasattr(g, "program"):
            g.program = ttProgram.Program()
            g.program.fromBytecode(b"")
    gasp = newTable("gasp")
    gasp.version = 1
    gasp.gaspRange = {0xFFFF: 0x000A}
    font["gasp"] = gasp


def victor_interp(thin, bold, statics, target, scale_y, gname, measure="o"):
    """Outline from Victor Mono, interpolated (or extrapolated) to the target stroke thickness."""
    t_thin = thickness(thin.getGlyphSet(), measure, scale=scale_y)
    t_bold = thickness(bold.getGlyphSet(), measure, scale=scale_y)
    t = max(0.0, min((target - t_thin) / (t_bold - t_thin), 1.6))
    a, b = record(thin.getGlyphSet(), gname), record(bold.getGlyphSet(), gname)
    if compatible(a, b):
        return lerp(a, b, t), t
    best = min(statics, key=lambda f: abs(thickness(f.getGlyphSet(), measure, scale=scale_y) - target))
    return record(best.getGlyphSet(), gname), t


# ---------------------------------------------------------------- naming

def style_names(weight, italic):
    typo_sub = ((weight if weight != "Regular" else "") + (" Italic" if italic else "")).strip() or "Regular"
    if weight in ("Regular", "Bold"):
        fam = FAMILY
        sub = (("Bold " if weight == "Bold" else "") + ("Italic" if italic else "")).strip() or "Regular"
    else:
        fam, sub = f"{FAMILY} {weight}", ("Italic" if italic else "Regular")
    full = f"{FAMILY} {typo_sub}"
    ps = f"{PS_FAMILY}-{typo_sub.replace(' ', '')}"
    return fam, sub, FAMILY, typo_sub, full, ps


def rename(font, weight, italic):
    fam, sub, tfam, tsub, full, ps = style_names(weight, italic)
    name = font["name"]
    copyright_ = COPYRIGHT_FIRA + (f"; script italics from Victor Mono, {COPYRIGHT_VICTOR}; italic capitals from Monaspace Radon, Copyright (c) 2023 GitHub (https://github.com/githubnext/monaspace)" if italic else "")
    copyright_ += f"; {COPYRIGHT_NERD}"
    values = {
        0: copyright_, 1: fam, 2: sub, 3: f"{VERSION};NONE;{ps}", 4: full, 5: f"Version {VERSION}", 6: ps,
        16: tfam, 17: tsub,
        10: "Halo Code: a modified Fira Code with MonoLisa-style feature tags, script italics (Victor Mono) "
        "and Nerd Fonts terminal symbols. SIL Open Font License 1.1.",
    }
    name.names = [n for n in name.names if n.nameID not in (7, 8, 9, 11, 12, 21, 22, 25)]
    for nid, val in values.items():
        name.removeNames(nameID=nid)
        name.setName(val, nid, 3, 1, 0x409)
        name.setName(val, nid, 1, 0, 0)
    os2 = font["OS/2"]
    os2.usWeightClass = WEIGHTS[weight]
    os2.achVendID = "NONE"
    sel = os2.fsSelection & ~0b1100001
    if italic:
        sel |= 1
    if weight == "Bold":
        sel |= 1 << 5
    if not italic and weight != "Bold":
        sel |= 1 << 6
    os2.fsSelection = sel | (1 << 7)
    font["head"].macStyle = (1 if weight == "Bold" else 0) | (2 if italic else 0)
    font["head"].fontRevision = float(VERSION)


# ---------------------------------------------------------------- GSUB analysis

def lookup_outputs(lookups, li, seen=None):
    seen = set() if seen is None else seen
    if li in seen:
        return set()
    seen.add(li)
    out = set()
    for st in lookups[li].SubTable:
        st = getattr(st, "ExtSubTable", st)
        if hasattr(st, "mapping"):
            for v in st.mapping.values():
                out |= set(v) if isinstance(v, (list, tuple)) else {v}
        if hasattr(st, "ligatures"):
            for v in st.ligatures.values():
                out |= {x.LigGlyph for x in v}
        for attr in ("ChainSubRuleSet", "ChainSubClassSet", "SubRuleSet", "SubClassSet"):
            for s in getattr(st, attr, None) or []:
                if s is None:
                    continue
                rules = (getattr(s, "ChainSubRule", None) or getattr(s, "ChainSubClassRule", None)
                         or getattr(s, "SubRule", None) or getattr(s, "SubClassRule", None) or [])
                for rule in rules:
                    for rec in rule.SubstLookupRecord:
                        out |= lookup_outputs(lookups, rec.LookupListIndex, seen)
        for rec in getattr(st, "SubstLookupRecord", None) or []:
            out |= lookup_outputs(lookups, rec.LookupListIndex, seen)
    return out


def liga_tokens(name):
    base = name.split(".")[0]
    return base.split("_")


def plan_features(font):
    """Split Fira Code's calt into MonoLisa's calt / liga / dlig / cv01-cv12 / ss13 groups."""
    gsub = font["GSUB"].table
    lookups = gsub.LookupList.Lookup
    by_tag = {}
    for fr in gsub.FeatureList.FeatureRecord:
        by_tag.setdefault(fr.FeatureTag, [])
        by_tag[fr.FeatureTag] += [i for i in fr.Feature.LookupListIndex if i not in by_tag[fr.FeatureTag]]

    groups = {f"cv{i:02d}": set() for i in range(1, 13)}
    calt_keep, liga, ss13, ligature_lookups = [], [], [], []
    for li in by_tag["calt"]:
        outs = {o for o in lookup_outputs(lookups, li) if o != "LIG"}
        names = {o for o in outs if o.endswith((".liga", ".seq"))}
        if "x.multiply" in outs:
            ss13.append(li)
            continue
        if not names:
            calt_keep.append(li)
            continue
        if all(n.startswith("underscore") or n.startswith("bar_underscore") for n in names):
            calt_keep.append(li)  # continuous ____ lines: a whitespace-style ligature
            liga.append(li)
            continue
        toks = set()
        for n in names:
            toks |= set(liga_tokens(n))
        seq = any(n.endswith(".seq") for n in names)
        if seq and all(n.startswith("numbersign") for n in names):
            groups["cv01"].add(li)
            continue
        ligature_lookups.append(li)
        ligs = {n for n in names if n.endswith(".liga")}
        if ligs & {"less_slash.liga", "slash_greater.liga", "less_slash_greater.liga"}:
            groups["cv02"].add(li)
        if ligs and toks <= {"less", "bar", "greater"} and "bar" in toks and toks & {"less", "greater"}:
            groups["cv03"].add(li)
        if seq and any(n.startswith(("hyphen", "bar_hyphen", "greater_hyphen", "less_hyphen", "bar_bar_hyphen", "greater_greater_hyphen")) for n in names):
            groups["cv04"].add(li)  # Fira's single hyphen-run rule: -> <- <-> --> |-> >-
        if ligs & {"less_equal.liga", "greater_equal.liga", "less_greater.liga"}:
            groups["cv05"].add(li)
        if seq and any("equal" in n for n in names):
            groups["cv09"].add(li)  # Fira's single "=" run rule: == === => ==> <== |= =/=
        if ligs and toks & {"greater"} and toks - {"less", "bar", "greater", "equal", "hyphen"}:
            groups["cv08"].add(li)
        if ligs and "equal" in toks and not toks <= {"less", "greater", "equal"}:
            groups["cv09"].add(li)
        if ligs & {"equal_equal.liga", "equal_equal_equal.liga"}:
            groups["cv09"].add(li)
        if ligs & {"period_period_equal.liga", "period_equal.liga"}:
            groups["cv10"].add(li)
        if "asciitilde" in toks:
            groups["cv11"].add(li)
        if "ampersand" in toks:
            groups["cv12"].add(li)

    # Every ligature rule belongs to exactly one toggle, so switching any one of them off
    # always changes something. Most specific group wins; dlig keeps whatever is left.
    priority = ["cv01", "cv02", "cv03", "cv04", "cv05", "cv10", "cv11", "cv12", "cv09", "cv08"]
    owner = {}
    for tag in priority:
        for li in groups[tag]:
            owner.setdefault(li, tag)
    for tag in groups:
        groups[tag] = {li for li in groups[tag] if owner.get(li) == tag}
    dlig = [li for li in ligature_lookups if li not in owner]

    plan = {"calt": calt_keep, "liga": liga, "dlig": dlig, "ss13": ss13}
    for tag, lis in groups.items():
        plan[tag] = sorted(lis)
    for new_tag, fira_tags in FROM_FIRA.items():
        lis = []
        for ft in fira_tags:
            lis += by_tag.get(ft, [])
        plan[new_tag] = sorted(set(plan.get(new_tag, [])) | set(lis))
    return plan


def add_lookup(font, mapping):
    gsub = font["GSUB"].table
    lookup = ot.Lookup()
    lookup.LookupType, lookup.LookupFlag = 1, 0
    st = ot.SingleSubst()
    st.mapping = dict(mapping)
    lookup.SubTable, lookup.SubTableCount = [st], 1
    gsub.LookupList.Lookup.append(lookup)
    gsub.LookupList.LookupCount = len(gsub.LookupList.Lookup)
    return len(gsub.LookupList.Lookup) - 1


def next_name_id(font):
    return max(256, max(n.nameID for n in font["name"].names) + 1)


def feature_params(font, tag):
    label = FEATURE_NAMES.get(tag)
    if not label:
        return None
    nid = next_name_id(font)
    font["name"].setName(label, nid, 3, 1, 0x409)
    if tag.startswith("ss"):
        p = ot.FeatureParamsStylisticSet()
        p.Version, p.UINameID = 0, nid
    else:
        p = ot.FeatureParamsCharacterVariants()
        p.Format, p.FeatUILabelNameID, p.FeatUITooltipTextNameID = 0, nid, 0
        p.SampleTextNameID, p.NumNamedParameters, p.FirstParamUILabelNameID = 0, 0, 0
        p.CharCount, p.Character = 0, []
    return p


def apply_features(font, plan):
    """Replace every cvNN/ssNN + calt with the plan; keep all other Fira features untouched."""
    gsub = font["GSUB"].table
    old = gsub.FeatureList.FeatureRecord
    # drop stale UI names from Fira's own stylistic sets
    font["name"].names = [n for n in font["name"].names if n.nameID < 256]
    replace = re.compile(r"^(cv\d\d|ss\d\d|calt|liga|dlig)$")
    kept = [(i, r) for i, r in enumerate(old) if not replace.match(r.FeatureTag)]
    new = []
    for tag in sorted(plan):
        if not plan[tag]:
            continue
        feat = ot.Feature()
        feat.FeatureParams = feature_params(font, tag)
        feat.LookupListIndex = sorted(plan[tag])
        feat.LookupCount = len(feat.LookupListIndex)
        rec = ot.FeatureRecord()
        rec.FeatureTag, rec.Feature = tag, feat
        new.append(rec)
    records = sorted([r for _, r in kept] + new, key=lambda r: r.FeatureTag)
    pos = {id(r): i for i, r in enumerate(records)}
    old_to_new = {i: pos[id(r)] for i, r in kept}
    new_idx = [pos[id(r)] for r in new]
    gsub.FeatureList.FeatureRecord = records
    gsub.FeatureList.FeatureCount = len(records)

    def patch(ls):
        if ls is None:
            return
        idx = sorted({old_to_new[i] for i in ls.FeatureIndex if i in old_to_new} | set(new_idx))
        ls.FeatureIndex, ls.FeatureCount = idx, len(idx)
        if ls.ReqFeatureIndex != 0xFFFF:
            ls.ReqFeatureIndex = old_to_new.get(ls.ReqFeatureIndex, 0xFFFF)

    for sr in gsub.ScriptList.ScriptRecord:
        patch(sr.Script.DefaultLangSys)
        for lr in sr.Script.LangSysRecord:
            patch(lr.LangSys)
    assert getattr(gsub, "FeatureVariations", None) is None


# ---------------------------------------------------------------- extra glyphs

def crossed_seven(font):
    gs = font.getGlyphSet()
    cap = font["OS/2"].sCapHeight
    adv = font["hmtx"]["seven"][0]
    y = cap * 0.46
    inside = []
    for x in range(0, adv, 4):
        pen = PointInsidePen(gs, (x, y))
        gs["seven"].draw(pen)
        if pen.getResult():
            inside.append(x)
    cx = sum(inside) / len(inside) if inside else adv / 2
    th = thickness(gs, "o") * 0.85
    half = adv * 0.2
    rec = record(gs, "seven")
    x0, x1, y0, y1 = cx - half, cx + half, y - th / 2, y + th / 2
    rec += [("moveTo", ((x0, y0),)), ("lineTo", ((x0, y1),)), ("lineTo", ((x1, y1),)),
            ("lineTo", ((x1, y0),)), ("closePath", ())]
    return to_ttglyph(rec)


def add_extras(font, victor_up):
    """ss04 alt g 2 and ss05 alt @ (from Victor Mono upright), ss14 crossed 7."""
    gs = font.getGlyphSet()
    xh, adv = font["OS/2"].sxHeight, font["hmtx"]["a"][0]
    thin, bold, statics = victor_up
    sy = xh / thin["OS/2"].sxHeight
    v_adv = thin["hmtx"]["a"][0]
    place = Transform(sy, 0, 0, sy, adv / 2 - (v_adv / 2) * sy, 0)
    extras = {}
    cap_sy = font["OS/2"].sCapHeight / thin["OS/2"].sCapHeight
    for src, dst, tag, s in (("g", "g.ss04", "ss04", sy), ("at", "at.alt", "ss05", cap_sy * 1.08)):
        # Victor's @ is compact: size it from cap height and keep its strokes a little lighter
        target = thickness(gs) * (1.0 if src == "g" else 0.8)
        rec, _ = victor_interp(thin, bold, statics, target, s, src)
        t = Transform(s, 0, 0, s, adv / 2 - (v_adv / 2) * s, 0 if src == "g" else -font["OS/2"].sCapHeight * 0.06)
        add_glyph(font, dst, to_ttglyph(rec, t), adv)
        extras.setdefault(tag, {})[src] = dst
    add_glyph(font, "seven.ss14", crossed_seven(font), adv)
    extras["ss14"] = {"seven": "seven.ss14"}
    return extras


def add_nerd_symbols(font, nerd):
    n_gs = nerd.getGlyphSet()
    n_upm = nerd["head"].unitsPerEm
    n_asc, n_desc = nerd["hhea"].ascent, nerd["hhea"].descent
    asc, desc = font["hhea"].ascent, font["hhea"].descent
    adv = font["hmtx"]["a"][0]
    cap = font["OS/2"].sCapHeight
    cmap = font.getBestCmap()
    sx_pl = adv / n_upm
    sy_pl = (asc - desc) / (n_asc - n_desc)
    powerline = Transform(sx_pl, 0, 0, sy_pl, 0, desc - n_desc * sy_pl)
    # Icons are drawn ICON_SCALE x one cell and overflow to the right, like the non-Mono
    # Nerd Fonts: prompts always put a space after an icon, so the overflow lands there.
    s = adv / n_upm * ICON_SCALE
    n_mid = (n_asc + n_desc) / 2
    icon = Transform(s, 0, 0, s, adv * 0.04, cap / 2 - n_mid * s)
    added = {}
    for cp, gname in sorted(nerd.getBestCmap().items()):
        if cp in cmap or cp < 0xE000:
            continue
        rec = record(n_gs, gname)
        if not rec:
            continue
        t = powerline if 0xE0A0 <= cp <= 0xE0D7 else icon
        new_name = f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:05X}"
        add_glyph(font, new_name, to_ttglyph(rec, t), adv)
        added[cp] = new_name
    for table in font["cmap"].tables:
        if table.format == 4:
            table.cmap.update({cp: g for cp, g in added.items() if cp <= 0xFFFF})
        elif table.format == 12:
            table.cmap.update(added)
    os2 = font["OS/2"]
    os2.ulUnicodeRange2 |= 1 << (60 - 32)  # Private Use Area
    os2.ulUnicodeRange3 |= 1 << (90 - 64)  # Supplementary PUA
    os2.usLastCharIndex = 0xFFFF
    return added


# ---------------------------------------------------------------- build

def is_upright_only(cp):
    return any(lo <= cp <= hi for lo, hi in UPRIGHT_RANGES)


def build(weight, italic, sources):
    font = TTFont(FIRA / f"FiraCode-{weight}.ttf")
    plan = plan_features(font)
    extras = add_extras(font, sources["victor_up"])
    for tag, mapping in extras.items():
        plan[tag] = sorted(set(plan.get(tag, [])) | {add_lookup(font, mapping)})
    add_nerd_symbols(font, sources["nerd"])

    if italic:
        italicize(font, plan, weight, sources)
    apply_features(font, plan)
    rename(font, weight, italic)
    return font


def italicize(font, plan, weight, sources):
    gs = font.getGlyphSet()
    upm = font["head"].unitsPerEm
    xh, adv = font["OS/2"].sxHeight, font["hmtx"]["a"][0]
    upright_glyphs = {g for cp, g in font.getBestCmap().items() if is_upright_only(cp)}
    target = thickness(gs) * ITALIC_WEIGHT_RATIO

    shear = Transform(1, 0, TAN, 1, -TAN * xh / 2, 0)
    recs = {g: record(gs, g) for g in font.getGlyphOrder()}
    strip_hinting(font)
    for g, rec in recs.items():
        set_glyph(font, g, to_ttglyph(rec, Transform() if g in upright_glyphs else shear), font["hmtx"][g][0])

    thin, bold, statics = sources["victor_it"]
    sy = xh / thin["OS/2"].sxHeight
    v_adv = thin["hmtx"]["a"][0]
    place = Transform(sy, 0, 0, sy, adv / 2 - (v_adv / 2) * sy, 0)
    cmap = font.getBestCmap()
    replaced = {}
    t_used = 0
    for cp, vname in thin.getBestCmap().items():
        if unicodedata.category(chr(cp)) != "Ll" or cp not in cmap:
            continue
        fname = cmap[cp]
        if fname in replaced:
            continue
        rec, t_used = victor_interp(thin, bold, statics, target, sy, vname)
        oblique = f"{fname}.oblique"
        add_glyph(font, oblique, font["glyf"][fname], font["hmtx"][fname][0])
        set_glyph(font, fname, to_ttglyph(rec, place), font["hmtx"][fname][0])
        replaced[fname] = oblique
    # Capitals: Monaspace Radon's hand-lettered italic caps, fitted to Fira's cap height + cell.
    radon = sources["radon_it"]
    r0 = radon[0]
    r_cap, r_adv = r0["OS/2"].sCapHeight, r0["hmtx"]["H"][0]
    cap = font["OS/2"].sCapHeight
    ry = cap / r_cap
    rx = min(ry, adv * 0.96 / r_adv)
    caps_target = thickness(gs, "O") * ITALIC_WEIGHT_RATIO
    best = min(radon, key=lambda f: abs(thickness(f.getGlyphSet(), "O", scale=ry) - caps_target))
    b_gs, b_cmap = best.getGlyphSet(), best.getBestCmap()
    place_caps = Transform(rx, 0, 0, ry, adv / 2 - (r_adv / 2) * rx, 0)
    n_caps = 0
    for cp, rname in b_cmap.items():
        if unicodedata.category(chr(cp)) != "Lu" or cp not in cmap:
            continue
        fname = cmap[cp]
        if fname in replaced:
            continue
        oblique = f"{fname}.oblique"
        add_glyph(font, oblique, font["glyf"][fname], font["hmtx"][fname][0])
        set_glyph(font, fname, cubic_to_ttglyph(record(b_gs, rname), place_caps), font["hmtx"][fname][0])
        replaced[fname] = oblique
        n_caps += 1
    print(f"  italic {weight}: {n_caps} capitals from {best['name'].getDebugName(4)}")

    # Fira's automatic variants (fi / Tl spacing, Turkish i) would otherwise sneak the oblique
    # design back in mid-word: give them the cursive outline too, keeping ss16 able to undo it.
    for g in list(font.getGlyphOrder()):
        base, _, suffix = g.partition(".")
        if suffix in ("salt_low", "loclTRK") and base in replaced:
            oblique = f"{g}.oblique"
            add_glyph(font, oblique, font["glyf"][g], font["hmtx"][g][0])
            set_glyph(font, g, font["glyf"][base], font["hmtx"][g][0])
            replaced[g] = oblique
    plan["ss16"] = [add_lookup(font, replaced)]

    font["post"].italicAngle = -ANGLE
    hhea = font["hhea"]
    hhea.caretSlopeRise, hhea.caretSlopeRun, hhea.caretOffset = upm, round(upm * TAN), 0
    print(f"  italic {weight}: weight t={t_used:.2f}, {len(replaced)} script glyphs")


def main():
    (DIST / "ttf").mkdir(parents=True, exist_ok=True)
    (DIST / "woff2").mkdir(parents=True, exist_ok=True)
    statics = ["Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold"]
    sources = {
        "victor_it": (
            TTFont(VICTOR / "VictorMono-ThinItalic.ttf"),
            TTFont(VICTOR / "VictorMono-BoldItalic.ttf"),
            [TTFont(VICTOR / f"VictorMono-{'' if w == 'Regular' else w}Italic.ttf") for w in statics],
        ),
        "victor_up": (
            TTFont(VICTOR / "VictorMono-Thin.ttf"),
            TTFont(VICTOR / "VictorMono-Bold.ttf"),
            [TTFont(VICTOR / f"VictorMono-{w}.ttf") for w in statics],
        ),
        "nerd": TTFont(NERD),
        "radon_it": [
            TTFont(RADON / f"MonaspaceRadon-{w}Italic.otf")
            for w in ["ExtraLight", "Light", "", "Medium", "SemiBold", "Bold", "ExtraBold"]
        ],
    }
    for weight in WEIGHTS:
        for italic in (False, True):
            font = build(weight, italic, sources)
            ps = style_names(weight, italic)[5]
            font.save(DIST / "ttf" / f"{ps}.ttf")
            font = TTFont(DIST / "ttf" / f"{ps}.ttf")
            font.flavor = "woff2"
            font.save(DIST / "woff2" / f"{ps}.woff2")
            print("built", ps)
            make_term_variant(DIST / "ttf" / f"{ps}.ttf")


# Terminal build: apps like iTerm2 / Terminal.app / Warp only apply calt + liga, so fold the
# recommended ligature set into calt. Every feature tag still exists and can still be toggled.
TERM_FAMILY, TERM_PS = "Halo Code Term", "HaloCodeTerm"
TERM_DEFAULT_ON = ["dlig", "cv01", "cv02", "cv03", "cv04", "cv05", "cv08", "cv09", "cv11", "cv12"]


def make_term_variant(src):
    font = TTFont(src)
    gsub = font["GSUB"].table
    by_tag = {}
    for fr in gsub.FeatureList.FeatureRecord:
        by_tag.setdefault(fr.FeatureTag, set()).update(fr.Feature.LookupListIndex)
    for fr in gsub.FeatureList.FeatureRecord:
        if fr.FeatureTag == "calt":
            merged = set(fr.Feature.LookupListIndex)
            for tag in TERM_DEFAULT_ON:
                merged |= by_tag.get(tag, set())
            fr.Feature.LookupListIndex = sorted(merged)
            fr.Feature.LookupCount = len(merged)
    for rec in font["name"].names:
        if rec.nameID in (1, 3, 4, 6, 16):
            s = rec.toUnicode()
            rec.string = s.replace(PS_FAMILY, TERM_PS) if rec.nameID in (3, 6) else s.replace(FAMILY, TERM_FAMILY)
    ps = font["name"].getDebugName(6)
    font.save(DIST / "ttf" / f"{ps}.ttf")
    font.flavor = "woff2"
    font.save(DIST / "woff2" / f"{ps}.woff2")
    print("built", ps)


if __name__ == "__main__":
    main()
