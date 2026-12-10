"""Funktionsteile: Gehäuse und Schublade mit allen Schnittstellen, geteilt, wenn ein Teil auch diagonal nicht aufs Bett passt (Schwalbe 45°, von oben gefügt).

Eigene Koordinaten wie system.py (x von vorn gesehen nach rechts, y vom Board nach vorn, z hoch),
Welt-X = −x (siehe sc_script.py). Alle Maße aus system.py.

python3 parts.py 5 2 4  → parts.json (solidcraft-cli run parts.json exportiert die STLs in Drucklage nach out/)
Der Web-Generator ruft assembly(web=True) über Pyodide auf und führt die Befehle mit Manifold aus.
"""
import json, math, sys
from sc_script import Script, r
from system import *
import labels

# halbe Schlitzbreite über y (gemessen); Mündung mit Elefantenfuß-Fase, Kopfraum um den Brücken-Durchhang tiefer
SLOT_BASE = [(7.65 + EF_CHAMFER, -1.0), (7.65 + EF_CHAMFER, 0.0), (7.65, EF_CHAMFER), (7.65, 0.438), (10.15, 2.938), (10.15, SLOT_DEPTH + MC_SAG)]
SLOT = [(w + MC_SLOT_ADJ, y) for w, y in SLOT_BASE]


def wbox(s, x0, x1, y0, y1, z0, z1, op=None, target=None, name=None):
    p = {"length": r(x1 - x0), "width": r(y1 - y0), "height": r(z1 - z0), "corner": [r(-x1), r(y0), r(z0)]}
    if op: p.update(operation=op, targets=[target])
    if name: p.update(body_name=name, operation="new")
    s.add("solid.box", **p)


def prism_xy(s, pts, z0, z1, op, target, name=None):
    """Profil in der Draufsicht (x, y) von z0 bis z1."""
    s.sk_xy(z0); s.poly([(-x, y) for x, y in pts]); s.extrude(z1 - z0, op, target, name)


def prism_xz(s, pts, y0, y1, op, target):
    """Profil in der Frontansicht (x, z) von y0 bis y1."""
    s.sk_xz(y0); s.poly(pts); s.extrude(y1 - y0, op, target)


def mag_xs(c, x0):
    """x der Magnetmitten: links vom linken, rechts vom rechten Schlitz."""
    xl, xr = x0 + c["W"] / 2 + c["slots"][0], x0 + c["W"] / 2 + c["slots"][-1]
    return [xl - MAG_X_OFF, xr + MAG_X_OFF]


def nose_y(c):
    """Nasenmitte (y) bei geschlossener Schublade."""
    return c["D"] - c["dr_d"] + NOSE_Y


def seams(c, x0, part="drawer"):
    """x der Stoßlinien (B-Grenzen zwischen den Druckstücken) von Schublade oder Gehäuse – sie teilen unabhängig."""
    pcs = c["pieces" if part == "drawer" else "case_pieces"]
    return [x0 + sum(pcs[:k + 1]) * B_UNIT for k in range(len(pcs) - 1)]


# ---------- Stoß ----------
def joint_cl(size):
    """Spiel je Flanke: die kleine Schwalbe (stehend gedruckt) braucht mehr als die große."""
    return JOINT_CL_S if size == JOINT_S else JOINT_CL


def joint_line(xs, y0, y1, tails):
    """Stoßlinie in der Draufsicht bei x = xs von y0 nach y1. tails: [(yc, (Hals, Tiefe), Seite)],
    Seite +1 = Zinken des linken Stücks ragt nach rechts. Flanken 45°, Kopf = Hals + 2·Tiefe.
    Gibt (Punkte, Spiel je Segment) zurück: Zinken mit ihrem Spiel, gerade Stücke mit JOINT_CL."""
    pts, cls = [(xs, y0)], []
    for yc, size, side in sorted(tails):
        neck, dep = size
        pts += [(xs, yc - neck / 2), (xs + side * dep, yc - neck / 2 - dep), (xs + side * dep, yc + neck / 2 + dep), (xs, yc + neck / 2)]
        cls += [JOINT_CL] + [joint_cl(size)] * 3
    return pts + [(xs, y1)], cls + [JOINT_CL]


def offset_line(pts, ds):
    """Polylinie je Segment um ds[i] nach rechts (in Laufrichtung) versetzen. Ecken auf Gehrung; wo die Gehrung
    weiter als 1,5·d hinausragt (spitze Außenecken), wird gefast – sonst rückt die Buchsenecke bis auf 0,02 mm an die Frontfläche."""
    def shifted(a, b, d):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); nx, ny = dy / L * d, -dx / L * d
        return (a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny)
    segs = [shifted(pts[i], pts[i + 1], ds[i]) for i in range(len(pts) - 1)]
    out = [segs[0][0]]
    for i, ((p1, p2), (q1, q2)) in enumerate(zip(segs, segs[1:])):
        d1, d2 = (p2[0] - p1[0], p2[1] - p1[1]), (q2[0] - q1[0], q2[1] - q1[1])
        den = d1[0] * d2[1] - d1[1] * d2[0]
        t = ((q1[0] - p1[0]) * d2[1] - (q1[1] - p1[1]) * d2[0]) / den
        m, v = (p1[0] + t * d1[0], p1[1] + t * d1[1]), pts[i + 1]
        if math.hypot(m[0] - v[0], m[1] - v[1]) > 1.5 * max(ds) and t > 1:   # spitze Außenecke: fasen statt Gehrung
            out += [p2, q1]
        else:
            out.append(m)
    return out + [segs[-1][1]]


def split(s, build, name, c, x0, y_range, z_range, tails, part="drawer"):
    """Teil bauen; ab b > SPLIT_B je Stück einmal komplett bauen und alles außerhalb des Stücks wegschneiden
    (rechte Stücke halten das Spiel der jeweiligen Schwalbe Abstand zur Stoßlinie). Gibt die Namen der Stücke zurück (links → rechts)."""
    xss = seams(c, x0, part)
    if not xss:
        build(name); return [name]
    x1 = x0 + c["W"]
    y0, y1 = y_range[0] - 5, y_range[1] + 5
    lines = [joint_line(xs, y0, y1, alternate(tails)) for xs in xss]
    names = []
    for k in range(len(xss) + 1):
        nm = f"{name}_{'AB'[k]}"; build(nm)
        if k > 0:                                                    # links vom Stück weg
            prism_xy(s, [(x0 - 10, y0)] + offset_line(*lines[k - 1]) + [(x0 - 10, y1)], *z_range, "cut", nm)
        if k < len(xss):                                             # rechts vom Stück weg
            prism_xy(s, lines[k][0] + [(x1 + 10, y1), (x1 + 10, y0)], *z_range, "cut", nm)
        names.append(nm)
    return names


def alternate(tails):
    return [(yc, size, 1 if i % 2 == 0 else -1) for i, (yc, size) in enumerate(tails)]


# ---------- Gehäuse ----------
def build_case(s, K, b, h, M, x0=0.0, z0=0.0, magnets=True, panels="light"):
    """Gehäuse (ggf. in Stücken). Gibt (case-Dict, Namen der Stücke) zurück. panels: system.PANELS."""
    c = case(b, h, M); D = c["D"]
    tails = [(T_BACK_BAND + GF / 2 + GF * k, JOINT_L) for k in range(M) if T_BACK_BAND + GF / 2 + GF * k + 7 <= D - 2]
    build = lambda nm: _case_body(s, nm, b, h, M, x0, z0, magnets, panels)   # große Schwalbe in Decke und Boden, je Gridfinity-Reihe
    return c, split(s, build, K, c, x0, (0, D), (z0 - 5, z0 + c["H"] + 5), tails, "case")


def case_panels(s, K, c, x0, z0, panels):
    """Top and floor between the solid strips (system.panel_fields): thinned from the inside to PANEL_T ("light"), and opened
    with 45° diamonds ("truss": floor, "truss_top": floor and top). The pocket's front end rises at 45° – in print (case on
    its back) it is the pocket roof."""
    if panels == "solid": return
    fields, (ya, yb) = panel_fields(c)
    ft, z1 = z0 + T_BOT, z0 + c["H"]; zc = z1 - T_TOP
    open_floor, open_top = panels in ("truss", "truss_top"), panels == "truss_top"
    for xa, xb in fields:
        d = T_BOT - PANEL_T
        s.sk_yz(x0 + xb); s.poly([(ya, ft - d), (yb - d, ft - d), (yb + 1, ft + 1), (ya, ft + 1)]); s.extrude(xb - xa, "cut", K)
        d = T_TOP - PANEL_T
        s.sk_yz(x0 + xb); s.poly([(ya, zc - 1), (yb + 1, zc - 1), (yb - d, zc + d), (ya, zc + d)]); s.extrude(xb - xa, "cut", K)
    for on, za, zb in ((open_floor, z0 - 1, ft + 1), (open_top, zc - 1, z1 + 1)):
        holes = [hp for xa, xb in fields for hp in truss_holes(x0 + xa, x0 + xb, ya, yb)] if on else []
        if holes:
            s.sk_xy(za)
            for hp in holes: s.poly([(-x, y) for x, y in hp])
            s.extrude(zb - za, "cut", K)


def _case_body(s, K, b, h, M, x0, z0, magnets, panels="light"):
    c = case(b, h, M); W, H, D = c["W"], c["H"], c["D"]
    x1, z1, ft = x0 + W, z0 + H, z0 + T_BOT
    e = EF_CHAMFER                                                   # Rückwand liegt auf dem Bett: Elefantenfuß-Fase rundum
    s.sk_xz(0); s.rrect(x0 + e, z0 + e, x1 - e, z1 - e, R_CASE - e); s.extrude(e, name=K, taper=45)
    s.sk_xz(e); s.rrect(x0, z0, x1, z1, R_CASE); s.extrude(D - e, "join", K)
    s.sk_xz(T_BACK_PLATE); s.rrect(x0 + T_SIDE, ft, x1 - T_SIDE, z1 - T_TOP, 1.0); s.extrude(D, "cut", K)
    case_panels(s, K, c, x0, z0, panels)
    for xs in c["slots"]:
        xm = x0 + W / 2 + xs
        wbox(s, xm - BAND_W / 2, xm + BAND_W / 2, T_BACK_PLATE - 0.01, T_BACK_BAND, ft - 0.01, z1 - T_TOP + 0.01, "join", K)
        # Gleitleiste, Stapelrippe oben, Stapelnut unten
        wbox(s, xm - GLIDE_W / 2, xm + GLIDE_W / 2, T_BACK_BAND - 0.01, D, ft - 0.01, ft + GLIDE_H, "join", K)
        prism_xz(s, [(xm - RIB_W0 / 2, z1 - 0.01), (xm + RIB_W0 / 2, z1 - 0.01), (xm + RIB_W1 / 2, z1 + RIB_H), (xm - RIB_W1 / 2, z1 + RIB_H)], RIB_END, D - RIB_END, "join", K)
        g0, g1, gh = RIB_W0 / 2 + RIB_CL, RIB_W1 / 2 + RIB_CL, RIB_H + RIB_CL
        prism_xz(s, [(xm - g0, z0 - 0.01), (xm + g0, z0 - 0.01), (xm + g1, z0 + gh), (xm - g1, z0 + gh)], RIB_END, D - RIB_END, "cut", K)
        # Multiconnect-Schlitz: Profil in der Draufsicht, senkrecht bis 4 mm unter Oberkante
        half = [(xm - w, y) for w, y in SLOT] + [(xm + w, y) for w, y in reversed(SLOT)]
        zs = z0 - 1.0 if not c["ramp"] else z0 + c["z_ramp"] - RAMP_R - 0.5
        prism_xy(s, half, zs, z1 - MC_SLOT_TOP, "cut", K)
        if c["ramp"]:
            s.add("solid.cylinder", radius=RAMP_R, height=SLOT[-1][1] + 1, base=[r(-xm), -1, r(z0 + c["z_ramp"])], axis=[0, 1, 0], operation="cut", targets=[K])
        else:                                                        # Einführung: Kopfraum an der offenen Unterkante tiefer
            yr, (dl, ll), hw = SLOT[-1][1], MC_LEAD, SLOT[-1][0] - 0.3
            s.sk_yz(xm + hw)
            s.poly([(yr - 0.3, z0 - 1), (yr + dl, z0 - 1), (yr + dl, z0), (yr - 0.3, z0 + ll * (dl + 0.3) / dl)])
            s.extrude(2 * hw, "cut", K)
    # Nut links (Anschlag) und rechts (vorn offen), mit Rastbuckel vor der geschlossenen Nase
    zn0, zn1 = ft + NUT_Z - NUT_H / 2, ft + NUT_Z + NUT_H / 2
    yn_front = nose_y(c) + 1.0
    yb0 = yn_front + DETENT_GAP; ramp = DETENT_H / math.tan(math.radians(DETENT_FLANK))
    bump_y = [yb0, yb0 + ramp, yb0 + ramp + 0.6, yb0 + 2 * ramp + 0.6]
    for side, xw, sgn, y_end in ((0, x0 + T_SIDE, -1, D - NUT_STOP), (1, x1 - T_SIDE, 1, D + 1)):
        xg = xw + sgn * NUT_D                                          # Nutgrund (sgn = nach außen in die Wand)
        lo, hi = sorted((xw - sgn * 0.01, xg))
        wbox(s, lo, hi, T_BACK_BAND - 0.5, y_end, zn0, zn1, "cut", K)
        xt = xg - sgn * DETENT_H                                       # Buckel ragt aus dem Nutgrund nach innen
        prism_xy(s, [(xg + sgn * 0.01, bump_y[0]), (xt, bump_y[1]), (xt, bump_y[2]), (xg + sgn * 0.01, bump_y[3])], zn0, zn1, "join", K)
    # Magnete: Leiste über die ganze Höhe, Tasche für den Klotz, Schacht von der Oberseite bis zur Magnethöhe
    zm = ft + MAG_Z
    xsl, xsr = x0 + W / 2 + c["slots"][0], x0 + W / 2 + c["slots"][-1]
    for xmg, sgn, xsl_ in zip(mag_xs(c, x0) if magnets else [], (-1, 1), (xsl, xsr)):
        bw = MAG_BLOCK_W / 2 + 1.5                               # außen 0,5 mm frei zur Seitenwand (keine deckungsgleichen Flächen)
        lo, hi = sorted((xmg + sgn * bw, xsl_ + sgn * (BAND_W / 2 - 0.3)))   # innen nur bis in die Schlitz-Leiste – nie in den Schlitz
        wbox(s, lo, hi, T_BACK_PLATE - 0.3, T_BACK_BAND, ft - 0.3, z1 - T_TOP + 0.3, "join", K)
        rw = MAG_BLOCK_W / 2 + 0.5                               # 0,5 Luft: der Klotz hat unten einen Elefantenfuß
        wbox(s, xmg - rw, xmg + rw, MAG_RECESS_Y, T_BACK_BAND + 0.01, ft + 0.1, zm + MAG_D / 2 + 2.5, "cut", K)
        wbox(s, xmg - MAG_SLOT_W / 2, xmg + MAG_SLOT_W / 2, MAG_FLOOR, MAG_FLOOR + MAG_SLOT_T[0], zm - MAG_D / 2, z1 + 1, "cut", K)


# ---------- Schublade ----------
def build_drawer(s, S, b, h, M, x0=0.0, z0=0.0, pull=0.0, magnets=True, label=True, fins=True, plate=False):
    """Schublade (ggf. in Stücken). Gibt (case-Dict, Namen der Stücke) zurück."""
    c = case(b, h, M)
    yb = c["D"] - c["dr_d"] + pull * c["travel"]; yfr = c["D"] + pull * c["travel"]
    floor = [(yb + POST + GF / 2 + GF * k, JOINT_L) for k in range(M + 1) if yb + POST + GF / 2 + GF * k + 9 <= yfr]
    tails = [(yb + POST / 2, JOINT_S)] + floor + [(yfr + FRONT_T / 2, JOINT_S)]   # kleine Schwalbe in Pfosten und Front
    build = lambda nm: _drawer_body(s, nm, b, h, M, x0, z0, pull, magnets, label, fins, plate)
    names = split(s, build, S, c, x0, (yb - 5, yfr + FRONT_T + GRIP_OUT), (z0 - 5, z0 + c["H"] + 5), tails)
    return c, names


def front_grip(s, S, c, x0, fz0, yf, g=None, xs=None):
    """Hakengriff unten an der Front: Lippe als flacher Bogen vor der Frontfläche, dahinter ein nach unten offener
    Fingerkanal (gap, davon gin in der Front) mit 45°-Spitzbogen als Dach. Wächst vom Bett – keine Stützen.
    g = grip_dims(...) (Standard: der Systemgriff), xs = Griffmitten (Standard: c["grips"] ab x0).
    arch = (Breite, Höhe, Fase): die Lippe ist unten offen (Bügel), Seiten senkrecht, oben 45°-Fasen und eine kurze Brücke."""
    g = g or grip_dims()
    a, so = g["w"] / 2, g["out"]
    Ro = (a * a + so * so) / (2 * so); Ri = Ro - g["lip"]; yc = yf + so - Ro    # Lippe außen/innen: konzentrische Bögen
    yk, ub, zh = yf - R_FRONT_EDGE - 0.3, yf - g["gin"], fz0 + g["h"]          # Lippe beginnt 0,3 hinter der gerundeten Frontkante
    gap, zt = g["gap"], fz0 + g["z"]
    ex = min(a - 1.0, math.sqrt(Ri * Ri - (ub + 1.0 - yc) ** 2))               # Kanal endet vor den Lippenenden, mindestens 1 mm tief
    yi = lambda x: yc + math.sqrt(Ri * Ri - x * x)
    for i, xg in enumerate(xs if xs is not None else [x0 + x for x in c["grips"]]):
        L, T = f"{S}_lip{i}", f"{S}_ch{i}"
        xk = math.sqrt(Ro * Ro - (yk - yc) ** 2)
        s.sk_xy(fz0)                                                            # Lippe: Bogen + Sehne in der Front
        s.add("sketch.line", points=[[r(-(xg - xk)), r(yk)], [r(-(xg + xk)), r(yk)]])
        s.add("sketch.arc.three_point", start=[r(-(xg + xk)), r(yk)], end=[r(-(xg - xk)), r(yk)], through=[r(-xg), r(yf + so)])
        s.extrude(g["z"] + 2.0, name=L)
        s.sk_yz(xg + xk + 1)                                                    # Oberseite 45°, trifft die Frontfläche auf z
        s.poly([(yk - 1, zt + yf - yk + 1), (yf + so + 1, zt - so - 1), (yf + so + 1, zt + 10), (yk - 1, zt + 10)])
        s.extrude(2 * xk + 2, "cut", L)
        s.add("solid.combine", target=S, tools=[L], operation="join")
        s.sk_xy(fz0 - 1)                                                        # Kanal: hinten gerade, vorn die Lippen-Innenseite
        s.add("sketch.line", points=[[r(-(xg - ex)), r(yi(ex))], [r(-(xg - ex)), r(ub)], [r(-(xg + ex)), r(ub)], [r(-(xg + ex)), r(yi(ex))]])
        s.add("sketch.arc.three_point", start=[r(-(xg + ex)), r(yi(ex))], end=[r(-(xg - ex)), r(yi(ex))], through=[r(-xg), r(yi(0))])
        s.extrude(g["h"] + gap / 2 + 2.0, name=T)
        s.sk_yz(xg + ex + 1)                                                    # Dach: Spitzbogen 45° über dem Kanal
        s.poly([(ub - 1, zh - 1), (ub + gap / 2, zh + gap / 2), (ub + gap + 1, zh - 1), (ub + gap + 1, zh + 20), (ub - 1, zh + 20)])
        s.extrude(2 * ex + 2, "cut", T)
        s.add("solid.combine", target=S, tools=[T], operation="cut")
        aw, ah, ac = g["arch"]
        if aw:                                                                  # Bügel: Öffnung unten in der Lippe
            w2 = aw / 2
            prism_xz(s, [(xg - w2, fz0 - 1), (xg - w2, fz0 + ah - ac), (xg - w2 + ac, fz0 + ah), (xg + w2 - ac, fz0 + ah),
                         (xg + w2, fz0 + ah - ac), (xg + w2, fz0 - 1)], yf - 1.0, yf + so + 1, "cut", S)




def label_at(c, x0=0.0, z0=0.0, pull=0.0):
    """Label field: centre x, bottom z, front face y – centred on the front, on split fronts on the left (wider) piece."""
    fx0, zb = x0 + REVEAL / 2, z0 + T_BOT + GLIDE_H
    lx = fx0 + (c["pieces"][0] * B_UNIT - REVEAL / 2) / 2 if len(c["pieces"]) > 1 else x0 + c["W"] / 2
    return lx, zb + c["front"][1] - 4 - LABEL_H, c["D"] + pull * c["travel"] + FRONT_T


def _drawer_body(s, S, b, h, M, x0, z0, pull, magnets, label, fins, plate):
    c = case(b, h, M); W, H, D = c["W"], c["H"], c["D"]
    x1, z1, ft = x0 + W, z0 + H, z0 + T_BOT
    tw, tf, dy = c["tw"], c["tf"], pull * c["travel"]
    dx0, dx1 = x0 + T_SIDE + C_SIDE, x1 - T_SIDE - C_SIDE
    yb, yfr = D - c["dr_d"] + dy, D + dy
    zb = ft + GLIDE_H; zt = zb + c["dr_h"]
    xss = seams(c, x0)
    if plate and not xss: tf = drawer_floor(b, M, plate=True)        # the printed-in grid stiffens the floor
    e = EF_CHAMFER                                                   # Boden liegt auf dem Bett: Elefantenfuß-Fase rundum
    s.sk_xy(zb); s.rrect(-(dx0 + e), yb + e, -(dx1 - e), yfr + 1.0 - e, R_DRAWER - e); s.extrude(e, name=S, taper=45)
    s.sk_xy(zb + e); s.rrect(-dx0, yb, -dx1, yfr + 1.0, R_DRAWER); s.extrude(c["dr_h"] - e, "join", S)
    s.sk_xy(zb + tf); s.rrect(-(dx0 + tw), yb + tw, -(dx1 - tw), yfr, 1.5); s.extrude(c["dr_h"], "cut", S)
    for xw, sgn in ((dx0 + tw, 1), (dx1 - tw, -1)):                  # Hohlkehle Seitenwand → Front, Bogen schneidet die Wand (nie tangential)
        k, Rf = 0.4, R_FRONT_IN
        cx, cy = xw + sgn * (Rf - k), yfr - Rf + k
        arc = [(cx - sgn * Rf * math.cos(a), cy + Rf * math.sin(a)) for a in (math.radians(i * 90 / 8) for i in range(9))]
        prism_xy(s, [(xw - sgn * k, yfr + k)] + arc, zb + tf - 0.3, zt - 0.3, "join", S)   # endet 0,3 unter der Wandkante (bündig scheitert in SolidCraft)
    if plate and not xss:                                            # Baseplate fest im Boden – nur ungeteilt: der Rückpfosten am Stoß steht im Gridfinity-Feld (offen)
        gf_plate(s, S, c, (dx0 + dx1) / 2, yb + tw, yfr, zb + tf, fins and c["fins"])
    for xs in xss:                                                   # Rückpfosten am Stoß ersetzt die dünne Rückwand
        wbox(s, xs - POST / 2, xs + POST / 2, yb, yb + POST, zb, zt, "join", S)
    if fins and c["fins"]:                                           # Gridfinity-Anschlagleisten (abwählbar: ohne Baseplate stören sie): Feld mittig auf 42·n + 0,5
        xc, half = (dx0 + dx1) / 2, (GF * c["n_gf"][0] + GF_CLEAR) / 2
        for xa, xb in ((xc - half - FIN_T, xc - half), (xc + half, xc + half + FIN_T)):
            wbox(s, xa, xb, yb + tw - 0.3, yfr - 0.5, zb + tf - 0.3, zb + tf + FIN_H, "join", S)
    # Front
    fx0, fx1 = x0 + REVEAL / 2, x1 - REVEAL / 2
    fz0, fz1 = zb, zb + c["front"][1]
    yf = yfr + FRONT_T
    s.slab(S, fx0, fz0, fx1, fz1, yfr, FRONT_T, R_FRONT_CORNER, R_FRONT_EDGE)
    xm = (fx0 + fx1) / 2
    front_grip(s, S, c, x0, fz0, yf)
    if label and c["label"]:                                         # Etikett mittig auf dem (breiteren) linken Stück
        lx, zl, _ = label_at(c, x0, z0, pull)
        labels.field(s, S, lx, zl, yf, c["label"])
    for xs in xss:                                                   # Scheinfuge: der Stoß liest sich als gewollte Linie
        e, ya = 0.2, yf - SEAM_V                                     # Spitze leicht ausgespart: Stoßlinie schneidet nie genau eine Kante
        s.sk_xy(fz0 - 1); s.poly([(-(xs - SEAM_V), yf + 0.01), (-(xs + SEAM_V), yf + 0.01), (-(xs + e), ya + e), (-(xs + e), ya - e), (-(xs - e), ya - e), (-(xs - e), ya + e)])
        s.extrude(fz1 - fz0 + 6, "cut", S)                              # über die ganze Fronthöhe, endet 5 mm darüber (1 mm darüber scheitert in SolidCraft)
    # Federzungen mit Nase (links Anschlag + Raste, rechts Raste)
    yn = yb + NOSE_Y; zc = ft + NUT_Z; ztop = ft + FINGER_TOP
    for xw, sgn in ((dx0, -1), (dx1, 1)):                           # xw = Außenfläche der Seitenwand, sgn = nach außen
        lo, hi = sorted((xw - sgn * (tw + 0.01), xw + sgn * 0.01))
        for ys in (yn - FINGER_W / 2 - FINGER_SLIT, yn + FINGER_W / 2):
            wbox(s, lo, hi, ys, ys + FINGER_SLIT, zb + tf, ztop + FINGER_SLIT, "cut", S)
        wbox(s, lo, hi, yn - FINGER_W / 2 - FINGER_SLIT, yn + FINGER_W / 2 + FINGER_SLIT, ztop, ztop + FINGER_SLIT, "cut", S)
        if tw > FINGER_T:                                            # Zunge innen auf FINGER_T dünner
            li, hi2 = sorted((xw - sgn * (tw + 0.01), xw - sgn * FINGER_T))
            wbox(s, li, hi2, yn - FINGER_W / 2, yn + FINGER_W / 2, zb + tf + 1.0, ztop, "cut", S)
        xo = xw + sgn * NOSE_OUT                                     # Nase: Unterseite 45°, vorn steil, hinten 30°-Rampe
        prism_xz(s, [(xw - sgn * 0.01, zc - NOSE_H / 2 - NOSE_OUT), (xo, zc - NOSE_H / 2), (xo, zc + NOSE_H / 2), (xw - sgn * 0.01, zc + NOSE_H / 2)][::(-1 if sgn < 0 else 1)],
                 yn - 2.95, yn + 1.0, "join", S)
        prism_xy(s, [(xw, yn - 3.0), (xo + sgn * 0.1, yn - 3.0), (xo + sgn * 0.1, yn - 3.0 + (NOSE_OUT + 0.1) / math.tan(math.radians(30)))][::(-1 if sgn < 0 else 1)],
                 zc - NOSE_H / 2 - NOSE_OUT - 0.1, zc + NOSE_H / 2 + 0.1, "cut", S)
    # Magnetklotz hinter der Rückwand, Schacht von oben (läuft als flache Nut in der Rückwand bis zur Oberkante)
    zm = ft + MAG_Z
    ykb = yb - (T_BACK_BAND + C_REAR) + MAG_BLOCK_Y                 # Klotz-Rückfläche
    for xmg in (mag_xs(c, x0) if magnets else []):
        bw = MAG_BLOCK_W / 2
        wbox(s, xmg - bw, xmg + bw, ykb, yb + 0.3, zb, zm + MAG_D / 2 + 2.0, "join", S)
        wbox(s, xmg - MAG_SLOT_W / 2, xmg + MAG_SLOT_W / 2, ykb + MAG_WALL, ykb + MAG_WALL + MAG_SLOT_T[1], zm - MAG_D / 2, zt + 1, "cut", S)


def gf_plate(s, S, c, xc, yi0, yi1, z0, ribs):
    """Gridfinity-Baseplate fest im Schubladenboden: Block über dem Feld (bis in die Leisten bzw. Rück-/Frontwand), je Zelle eine
    Tasche mit dem Standardprofil bis auf den Boden. Jede Tasche ist ein Werkzeug aus drei Abschnitten, die sich ≥ 0,15 überlappen
    und nie tangential treffen (Regel 11) – daher kleine senkrechte Absätze an den Profilknicken; oben bleibt GF_BP_RIDGE Grat."""
    n, m = c["n_gf"]
    half = (GF * n + GF_CLEAR) / 2
    zt = z0 + GF_BP_TOP
    wbox(s, xc - half - (0.3 if ribs else 0.0), xc + half + (0.3 if ribs else 0.0), yi0 - 0.3, yi1 + 0.3, z0 - 0.3, zt, "join", S)
    a, v, t = GF_BP_H
    hb, k = GF / 2 - a - t, GF_BP_RIDGE / 2                         # halbe Taschenbreite unten; Grat-Versatz
    yc = (yi0 + yi1) / 2
    for i in range(n):
        for j in range(m):
            cx, cy, T = xc + (i - (n - 1) / 2) * GF, yc + (j - (m - 1) / 2) * GF, f"{S}_gp{i}{j}"
            def seg(z, hw, d, taper, first=False):
                s.sk_xy(z); s.rrect(-(cx - hw), cy - hw, -(cx + hw), cy + hw, GF_BP_R - (GF / 2 - hw))
                s.extrude(d, None if first else "join", None if first else T, T if first else None, taper)
            seg(z0, hb, a + 0.15, 45, True)                           # untere 45°-Fase (Bins setzen hier auf)
            seg(z0 + a - 0.15, hb + a, v + 0.5, None)                 # senkrecht
            seg(z0 + a + v - 0.15, hb + a - k, t + 0.45, 45)          # obere Fase, endet 0,3 über dem Block
            s.add("solid.combine", target=S, tools=[T], operation="cut")


# ---------- Ein Modul: Bauteile + Drucklage ----------
def assembly(b, h, M, parts="both", magnets=True, label=True, web=False, fins=True, plate=False, label_text="", panels="light"):
    """Gehäuse und Schublade in Einbaulage (geschlossen) + Druckliste.
    prints: je Stück Körpername, Teil, Drehung um X für die Drucklage und um Z (45 = diagonal aufs Bett, `case_rot`/`drawer_rot`) in Grad, Druckhilfen (`aids`: Körper, die nur
    in die STL gehören, nicht in die Vorschau – derzeit keine) und Dateiname."""
    s = Script(web=web)
    c = case(b, h, M); prints = []
    if parts in ("both", "case"):
        _, ks = build_case(s, "Case", b, h, M, magnets=magnets, panels=panels)
        prints += [dict(body=k, part="case", rot_x=90, rot_z=r, aids=[]) for k, r in zip(ks, c["case_rot"])]     # Rückwand aufs Bett
    if parts in ("both", "drawer"):
        _, ss = build_drawer(s, "Drawer", b, h, M, magnets=magnets, label=label, fins=fins, plate=plate)
        prints += [dict(body=k, part="drawer", rot_x=0, rot_z=r, aids=[]) for k, r in zip(ss, c["drawer_rot"])]  # Boden aufs Bett
        if label and label_text.strip() and c["label"]:              # printed label, sitting in the field; prints face up
            lx, zl, yf = label_at(c)
            labels.build_label(s, "Label", label_text, c["pieces"][0], lx, zl, yf - LABEL_D)
            prints.append(dict(body="Label", part="label", rot_x=90, rot_z=180, aids=[]))   # 180: reads from the front of the printer
    for i, p in enumerate(prints):
        suffix = "_" + p["body"][-1] if p["body"][-2] == "_" else ""
        p["file"] = f"{i + 1:02d}_{p['part']}_{b}x{h}x{M}{suffix}_1x.stl" if p["part"] != "label" else f"{i + 1:02d}_label_{b}x_1x.stl"
    return dict(commands=s.c, prints=prints, case=c)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    b, h, M = map(int, args[:3]) if len(args) >= 3 else (2, 2, 4)
    only = next((a[2:] for a in sys.argv if a in ("--case", "--drawer")), "both")
    text = next((a[8:] for a in sys.argv if a.startswith("--label=")), "")
    panels = next((a[9:] for a in sys.argv if a.startswith("--panels=")), "light")
    job = assembly(b, h, M, parts=only, plate="--plate" in sys.argv, fins="--no-fins" not in sys.argv, label_text=text, panels=panels)
    cmds = job["commands"]
    for p in job["prints"]:
        if p["aids"]: cmds.append({"command": "solid.combine", "params": {"target": p["body"], "tools": p["aids"], "operation": "join"}})
        if p["rot_x"]: cmds.append({"command": "solid.move", "params": {"bodies": [p["body"]], "axis": [1, 0, 0], "angle": f"{p['rot_x']} deg"}})
        if p["rot_z"]: cmds.append({"command": "solid.move", "params": {"bodies": [p["body"]], "axis": [0, 0, 1], "angle": f"{p['rot_z']} deg"}})   # diagonal aufs Bett
        cmds.append({"command": "file.export", "params": {"path": f"out/{p['file']}", "bodies": [p["body"]], "quality": "fine"}})
    json.dump({"commands": cmds}, open("parts.json", "w"), indent=1)
    print("parts.json", [p["file"] for p in job["prints"]])
