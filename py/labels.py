"""Labels for the drawer label field: the field pocket, the printed label (separate one-colour print) and a paper sticker sheet.

Text is set in Bangers (SIL Open Font License 1.1, fonts/OFL.txt) from label_font.json – glyph outlines flattened to
polygons by fonts/make_label_font.py, so no font library is needed (also runs in Pyodide).
Coordinates as in system.py; the label is modelled where it sits in the front (face towards +y) and turned face up for print.
All dimensions come from system.py.
"""
import json, math, os
from system import *

_FONT = None


def font():
    global _FONT
    if _FONT is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "label_font.json"), encoding="utf-8") as f: _FONT = json.load(f)
    return _FONT


def plate_size(b):
    """Printed label (length, height) for a module of width b."""
    return label_w(b) - 2 * LABEL_CL, LABEL_H - 2 * LABEL_CL


def layout(text, box_w, box_h, cap=LABEL_CAP):
    """One line of text, centred on (0, 0) and scaled down until its ink fits box_w × box_h.
    Returns dict(loops=[[(u, v), …] per glyph], cap=cap height in mm, missing=characters the font does not have)."""
    F = font(); G, K = F["glyphs"], F["kern"]
    text = " ".join(text.split()).upper()          # Bangers has capitals only (lower case = upper case)
    glyphs, x, prev, missing = [], 0, None, ""
    for ch in text:
        g = G.get(ch)
        if g is None: missing += ch; continue
        if prev: x += K.get(prev + ch, 0)
        if g["loops"]: glyphs.append([[(x + l[i], l[i + 1]) for i in range(0, len(l), 2)] for l in g["loops"]])   # a space has none
        x += g["adv"]; prev = ch
    pts = [p for gl in glyphs for l in gl for p in l]
    if not pts: return dict(glyphs=[], cap=0.0, missing=missing)
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    cx, cy = (x0 + x1) / 2, F["cap"] / 2                # centred on the capitals, so accents and descenders do not shift the line
    k = min(cap / F["cap"], box_w / (x1 - x0), box_h / 2 / max(y1 - cy, cy - y0))
    out = [[[((u - cx) * k, (v - cy) * k) for u, v in l] for l in gl] for gl in glyphs]
    return dict(glyphs=out, cap=F["cap"] * k, missing=missing)


def text_box(b):
    L, H = plate_size(b)
    return L - 2 * LABEL_PAD, H - 2 * 2.0


def field(s, S, lx, zl, yf, lw):
    """Label pocket in the front face yf: lw × LABEL_H from zl, LABEL_D deep, both ends undercut at 45° (dovetail in the
    horizontal section – prints without overhang). The undercut tool runs 0.3 below the floor and its slope crosses the end
    wall instead of starting on it (rule 11)."""
    yd = yf - LABEL_D
    s.sk_xz(yd); s.rrect(lx - lw / 2, zl, lx + lw / 2, zl + LABEL_H, LABEL_R); s.extrude(LABEL_D + 1.0, "cut", S)
    for sg in (1, -1):
        xe, u = lx + sg * lw / 2, LABEL_UC
        pts = [(xe - sg * 0.5, yd - 0.3), (xe + sg * (u + 0.3), yd - 0.3), (xe - sg * 0.3, yd + u + 0.3), (xe - sg * 0.5, yd + u + 0.3)]
        _prism_xy(s, pts if sg > 0 else pts[::-1], zl + LABEL_KEY, zl + LABEL_H - LABEL_KEY, "cut", S)


def _prism_xy(s, pts, z0, z1, op, target, name=None):
    s.sk_xy(z0); s.poly([(-x, y) for x, y in pts]); s.extrude(z1 - z0, op, target, name)


def build_label(s, S, text, b, lx, zl, yd):
    """Printed label sitting in a field of a b-wide module: centre lx, field bottom zl, pocket floor yd (back face on the floor).
    Plate with elephant-foot chamfer on its back, 45° keys at both ends under the lips, raised Bangers text on the face.
    Returns the text layout (cap height, missing characters)."""
    L, H = plate_size(b)
    e, rad = EF_CHAMFER, LABEL_R - LABEL_CL
    x0, x1, z0, z1 = lx - L / 2, lx + L / 2, zl + LABEL_CL, zl + LABEL_H - LABEL_CL
    s.sk_xz(yd); s.rrect(x0 + e, z0 + e, x1 - e, z1 - e, rad - e); s.extrude(e, name=S, taper=45)
    s.sk_xz(yd + e); s.rrect(x0, z0, x1, z1, rad); s.extrude(LABEL_T - e, "join", S)
    u = LABEL_UC
    for sg in (1, -1):                                   # key: parallel to the undercut, LABEL_CL away; slope crosses the end face
        xe = lx + sg * L / 2
        pts = [(xe - sg * 0.3, yd), (xe + sg * u, yd), (xe - sg * 0.3, yd + u + 0.3)]
        _prism_xy(s, pts if sg > 0 else pts[::-1], zl + LABEL_KEY + LABEL_CL, zl + LABEL_H - LABEL_KEY - LABEL_CL, "join", S)
    t = layout(text, *text_box(b))
    yt = yd + LABEL_T - 0.3                             # letters start 0.3 inside the plate (never on its face)
    for gl in t["glyphs"]:
        s.sk_xz(yt)
        for l in gl: s.poly([(lx + u_, zl + LABEL_H / 2 + v) for u_, v in l])
        s.extrude(LABEL_TXT + 0.3, "join", S)
    return dict(cap=t["cap"], missing=t["missing"])


def sheet_slots(sizes):
    """Labels on the print bed (front orientation: x along the label, z = rows), bed after turning face up.
    sizes: b per label. Returns [(plate index, lx, zl)] – a new plate starts when the bed (BED_LIM) is full."""
    out, plate, x, z, row_h = [], 0, 0.0, 0.0, LABEL_H + LABEL_GAP
    for b in sizes:
        L = plate_size(b)[0] + 2 * LABEL_UC                 # with the keys at both ends
        if x and x + L > BED_LIM: x, z = 0.0, z + row_h
        if z + LABEL_H > BED_LIM: plate, x, z = plate + 1, 0.0, 0.0
        out.append((plate, x + L / 2, z)); x += L + LABEL_GAP
    return out


def label_job(items, web=False):
    """items: [{text, b}] → command script with one body per bed plate ("Labels_1", …), prints and per-label layout info."""
    from sc_script import Script
    s = Script(web=web)
    info, plates = [], []
    for k, (it, (pl, lx, zl)) in enumerate(zip(items, sheet_slots([it["b"] for it in items]))):
        body = f"Labels_{pl + 1}"
        first = body not in plates
        info.append(dict(build_label(s, body if first else f"Label_{k}", it["text"], it["b"], lx, zl, 0.0), plate=pl + 1))
        if first: plates.append(body)
        else: s.add("solid.combine", target=body, tools=[f"Label_{k}"], operation="join")
    prints = [dict(body=n, part="label", rot_x=90, rot_z=180, aids=[], file=f"labels_{i + 1}.stl") for i, n in enumerate(plates)]
    return dict(commands=s.c, prints=prints, labels=info)


def _path(glyphs, ox, oy):
    """SVG path data (y down) of a layout centred on (ox, oy)."""
    return " ".join("M" + " L".join(f"{ox + u:.2f} {oy - v:.2f}" for u, v in l) + " Z" for gl in glyphs for l in gl)


def sticker_sheets(items):
    """Paper stickers for the label field, 1:1 on A4 (SHEET): rounded cut line and the same Bangers text in black.
    items: [{text, b}] → list of SVG pages."""
    PW, PH, m, gap = SHEET
    pages, x, y = [[]], m, m
    for it in items:
        w, h = label_w(it["b"]) - 2 * STICKER_CL, LABEL_H - 2 * STICKER_CL
        if x + w > PW - m: x, y = m, y + h + gap
        if y + h > PH - m - 12: pages.append([]); x, y = m, m
        t = layout(it["text"], w - 2 * LABEL_PAD, h - 2 * 1.5)
        pages[-1].append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{LABEL_R - STICKER_CL:.2f}" fill="none" stroke="#999" stroke-width="0.2"/>'
                         f'<path d="{_path(t["glyphs"], x + w / 2, y + h / 2)}" fill="#000" fill-rule="evenodd"/>')
        x += w + gap
    foot = (f'<line x1="{m}" y1="{PH - m}" x2="{m + 50}" y2="{PH - m}" stroke="#000" stroke-width="0.3"/>'
            f'<text x="{m + 53}" y="{PH - m + 1}" font-family="sans-serif" font-size="3">Print at 100 % (no scaling): this line is 50 mm. Cut along the grey line.</text>')
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW:g}mm" height="{PH:g}mm" viewBox="0 0 {PW:g} {PH:g}">'
            f'<rect width="{PW:g}" height="{PH:g}" fill="#fff"/>{"".join(p)}{foot}</svg>' for p in pages]


def preview(items):
    """Text layout per label for the UI: SVG path in a viewBox of the label (mm), cap height, missing characters."""
    out = []
    for it in items:
        L, H = plate_size(it["b"])
        t = layout(it["text"], *text_box(it["b"]))
        out.append(dict(w=L, h=H, d=_path(t["glyphs"], L / 2, H / 2), cap=t["cap"], missing=t["missing"]))
    return out
