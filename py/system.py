"""Fachwerk – Multiboard drawer system v4.1: einzige Quelle aller Maße.

Jede Generator-Datei importiert von hier, nichts wird woanders neu festgelegt.
Ein Teil wird nur über (b, h, M) beschrieben:
  b = Breite  in B-Einheiten  (50 mm = 2 Multiboard-Raster, 1 Gridfinity-Feld)
  h = Höhe    in H-Einheiten  (25 mm = 1 Multiboard-Raster)
  M = Tiefe   in Gridfinity-Feldern (42 mm)
Koordinaten: x Breite (0 = Mitte), y Tiefe (0 = Board-Seite, + nach vorn), z Höhe (0 = Gehäuseunterkante).

`python3 system.py` prüft alle Regeln und druckt den Katalog.
`python3 system.py --schema` gibt das Parameter-Schema für den Web-Generator als JSON aus.

Klasse-B-Werte (Passungen, Druckerprofil) lassen sich pro Drucker überschreiben:
  FW_OVERRIDES='{"C_SIDE": 0.4, "BED": 220}' python3 system.py
Der Web-Generator macht genau das. Alle abgeleiteten Werte und Grenzen folgen daraus.
"""
import json, math, os, sys

NAME, VERSION = "Fachwerk", "4.2"
_OVR = json.loads(os.environ.get("FW_OVERRIDES") or "{}")
_DEFAULTS = {}


def _p(name, v):
    """Klasse B: Standardwert v, pro Druckerprofil überschreibbar."""
    _DEFAULTS[name] = v
    return float(_OVR.get(name, v))

# ---------- Raster ----------
B_UNIT = 50.0          # Außenbreite pro b – zwei Gehäuse b=1 sind exakt so breit wie eines mit b=2
H_UNIT = 25.0          # Außenhöhe pro h – stapelt lückenlos im 25er Board-Raster
GF = 42.0              # Gridfinity-Feld
GF_CLEAR = 0.5         # Innenmaß = 42·n + 0.5 (Baseplate 42·n hat 0,25 Luft je Seite)
MC_PITCH = 50.0        # Multiconnect-Schlitzabstand (Connector auf jedem 2. Loch)

# ---------- Drucker ----------
BED = _p("BED", 250.0)               # Druckbett 250 × 250 (quadratisch)
BED_MARGIN = _p("BED_MARGIN", 5.0)   # Rand je Seite → nutzbar 240 × 240 (Skirt, Kalibrierlinie)
Z_MAX = _p("Z_MAX", 250.0)           # Druckhöhe (vom Nutzer bestätigt)
BED_LIM = BED - 2 * BED_MARGIN
B_CAP, H_CAP, M_CAP = 8, 8, 8        # Systemgrenzen; die Druckergrenzen B_MAX, H_MAX, M_MAX werden unten berechnet

# ---------- Gehäuse (Korpus) ----------
T_SIDE = 2.0           # Seitenwand (enthält Nut 0,9 → 1,1 bleiben)
T_TOP = 1.6
T_BOT = 2.4            # enthält unten die Stapelnut (1,2 tief → 1,2 bleiben)
T_BACK_PLATE = 2.0     # Rückwand zwischen den Schlitz-Leisten
T_BACK_BAND = 6.5      # Schlitz-Leiste (Multiconnect braucht 6,5); zugleich hinterer Anschlag der Schublade
BAND_W = 2 * 10.15 + 2 * 4.0   # Leistenbreite um einen Schlitz
R_CASE = 3.0           # die vier Längskanten (vorn→hinten) – gestapelt ergibt das eine saubere Schattenfuge
DEPTH_ADD = 11.0       # Gehäusetiefe = 42·M + 11, für jede Breite gleich
GLIDE_H, GLIDE_W = 0.4, 4.0    # Gleitleisten auf dem Gehäuseboden, je B-Mitte eine, laufen in Druckrichtung

# ---------- Stapelrippe (Verbund zwischen Gehäusen) ----------
# Oben je B-Einheit eine Trapezrippe, unten die passende Nut. Ohne Hinterschnitt → Gehäuse lassen sich
# weiter senkrecht auf Multiconnect einhängen. Liegt auf jeder B-Mitte, also passt jede Kombination (auch versetzt).
RIB_H, RIB_W0, RIB_W1 = 1.0, 8.0, 5.0   # Höhe, Breite unten, Breite oben
RIB_CL = _p("RIB_CL", 0.2)        # Nut = Rippe + 0,2 rundum (Kamm v3.1: 0,20 am besten)
RIB_END = 4.0         # Rippe/Nut enden 4 mm vor Front und Rückseite

# ---------- Stoß (Teilung großer Teile) ----------
# Teilung nur auf B-Grenzen. Ein Profil für alles: Schwalbe mit 45°-Flanken → in jeder Drucklage stützenfrei.
# Alle Stöße fügen sich senkrecht (z) – dieselbe Richtung wie das Einhängen auf Multiconnect.
SPLIT_B = int(BED_LIM // B_UNIT)   # gerade auf dem Bett einteilig bis hier (240 → 4); diagonal (45°) oft mehr, siehe split()
JOINT_L = (6.0, 4.0)   # (Hals, Tiefe) groß: Böden und Gehäusedecke/-boden, Kopf = Hals + 2·Tiefe = 14
JOINT_S = (3.0, 2.0)   # klein: senkrechte Leiste in Front (8 mm) und Rückpfosten (8 × 8), Kopf 7
JOINT_CL = _p("JOINT_CL", 0.15)   # Spiel je Flanke, große Schwalbe (Böden, Gehäusedecke/-boden)
JOINT_CL_S = _p("JOINT_CL_S", 0.20)   # Spiel je Flanke, kleine Schwalbe (Front, Rückpfosten – stehend gedruckt, braucht mehr)
# Der Stoß ist zum Kleben ausgelegt (Sekundenkleber-Gel): Spiel = Klebefuge. Ohne Kleber hält er formschlüssig, nur nach oben nicht.
JOINT_PITCH = GF       # Zinken in jeder Gridfinity-Reihe, abwechselnd links/rechts angeformt
POST = 8.0             # Rückpfosten am Stoß (je Hälfte 4 mm)
SEAM_V = 1.5           # Scheinfuge vorn: 1,5 × 45° je Seite – der Stoß liest sich als gewollte Linie

# ---------- Warp-Schutz ----------
R_BED_MIN = 3.0        # jede Ecke, die auf dem Bett liegt, mindestens R3 (keine Spannungsspitze)
RELIEF_W, RELIEF_D = 0.8, 0.6   # Entlastungsnuten in Bettflächen > 100 mm, im 42er Raster
RELIEF_FROM = 100.0
EF_CHAMFER = 0.4       # Elefantenfuß-Fase 45° an Bettkanten: Gehäuse-Rückseite, Schubladenboden, Schlitzmündung
SOLID_MAX = 4.0        # dicker als 4 mm nie massiv konstruieren → Infill/Hohlraum

# ---------- Spiel ----------
C_SIDE = _p("C_SIDE", 0.35)      # Schublade ↔ Seitenwand je Seite
C_TOP = _p("C_TOP", 0.8)          # Schublade ↔ Decke
C_REAR = 2.0           # Schublade ↔ Schlitz-Leiste (Platz für die zwei Magnetschächte hintereinander)
C_BIN_TOP = 0.8        # Gridfinity-Bin ↔ Decke
GF_PLATE_LIFT = 1.0    # ANNAHME: Bin in Baseplate sitzt bis 1 mm höher als auf dem Boden
# Eingedruckte Baseplate (optional, `plate`): Gridfinity-Standardprofil von unten 2,15 × 45° · 1,8 senkrecht · 0,7 × 45°,
# oben 42 mit R4. Taschen bis auf den Boden (Bins stehen wie auf einer eingelegten Baseplate auf dem Boden).
GF_BP_H = (2.15, 1.8, 0.7)
GF_BP_TOP = sum(GF_BP_H)   # 4,65
GF_BP_R = 4.0
GF_BP_RIDGE = 0.3          # Grat oben zwischen zwei Taschen (Standard 0) – sonst berühren sich die Taschen (Regel 11)

# ---------- Schublade ----------
FRONT_T = 8.0          # Vorgesetzte Front, deckt die Gehäusekante – ragt 8 mm vor das Gehäuse
REVEAL = 3.0           # Fuge zwischen allen Fronten, waagrecht wie senkrecht gleich → Front = (W − 3) × (H − 3)
R_FRONT_CORNER = 3.0   # Ecken der Front in der Ansicht (= R_CASE)
R_FRONT_EDGE = 1.5     # Kante Frontfläche
R_DRAWER = 4.0         # senkrechte Außenecken des Schubladenkörpers (liegen auf dem Bett)
# Hakengriff unten an der Front (v4.1): Lippe steht vor, dahinter ein nach unten offener Fingerkanal, Dach als 45°-Spitzbogen
# → wächst vom Bett, keine Stützen. Für alle Größen gleich; die Lippe ist in der Draufsicht ein flacher Bogen.
GRIP_W = 35.0          # Breite der Lippe an der Frontfläche (zwei Finger)
GRIP_GAP = 8.0         # Fingerkanal vorn–hinten (Referenz-Schublade: 8 mm „da passt der Finger wirklich rein“)
GRIP_IN = 5.0          # davon in die Front geschnitten (3 mm Front bleiben dahinter)
GRIP_LIP = 2.4         # Lippendicke
GRIP_H = 14.5          # Kanal senkrecht, darüber der Spitzbogen (+ GRIP_GAP/2) – Griffprobe 07 Variante A gewählt
GRIP_SKIN = 1.8        # Wand über dem Kanaldach (senkrecht zur 45°-Oberseite)
GRIP_OUT = GRIP_GAP - GRIP_IN + GRIP_LIP                       # Überstand der Lippe vor die Frontfläche (Mitte)
GRIP_Z = GRIP_H + (GRIP_GAP - GRIP_IN) + GRIP_SKIN * math.sqrt(2)   # Griffoberkante an der Frontfläche: 45°-Dach mit Wand über dem Kanal
GRIP_SEAM = JOINT_S[1] + JOINT_CL_S + SEAM_V + 1.0             # Abstand Lippenende ↔ Stoß; sonst je Stück ein Griff
GRIP_ARCH = (16.0, 10.0, 3.0)  # Bügel-Öffnung unten in der Lippe (Breite, Höhe, 45°-Fase oben): Finger von vorn unter die Lippe.
                               # Oben eine kurze Brücke (Breite − 2·Fase, wie der Magnetschacht); Breite 0 = Lippe bis aufs Bett


def grip_dims(**over):
    """Maße eines Hakengriffs; over = Abweichungen (Griffprobe). out = Überstand vor die Front, z = Oberkante an der Frontfläche."""
    g = dict(w=GRIP_W, gap=GRIP_GAP, gin=GRIP_IN, lip=GRIP_LIP, h=GRIP_H, skin=GRIP_SKIN, arch=GRIP_ARCH)
    g.update(over)
    g["out"] = g["gap"] - g["gin"] + g["lip"]
    g["z"] = g["h"] + g["gap"] - g["gin"] + g["skin"] * math.sqrt(2)
    return g


# Griffprobe (testfit 07, erledigt: A gewählt und als Standard übernommen): zwei Varianten auf einer h=1-Front, Dummy-Front 3 mm darunter.
# A Bügel: Kanal halb in der Front, Lippe unten 16 × 10 offen – Finger von vorn unter die Lippe, Kuppe hakt dahinter nach oben
# B Kanal ganz vor der Front (wie die Referenz-Schublade) – Finger von unten in den Kanal
GRIP_PROBE = {"A": dict(gin=5.0, h=14.5, skin=1.8, arch=(16.0, 10.0, 3.0)), "B": dict(gin=0.5, h=8.0, skin=2.4, arch=(0.0, 10.0, 3.0))}
R_FRONT_IN = 4.0       # Hohlkehle innen zwischen Seitenwand und Front (v3.1 ist dort gebrochen)
LABEL_H, LABEL_D = 12.0, 1.2   # Etikettfeld (nur h ≥ 2 und b ≥ 2), 4 mm unter der Frontoberkante (unten sitzt der Griff)
# Label field: takes a paper sticker or a printed label (separate print, one colour, Bangers). Both ends are undercut at 45°
# along their straight part: the printed label is bowed slightly, its ends go under the lips and it snaps flat (or is glued).
LABEL_W = {2: 44.0, 3: 66.0}   # field width for a (widest) front piece of b = 2 / b ≥ 3 – two label sizes for the whole system
def label_w(b): return LABEL_W[min(b, 3)]   # case()["label"]: the module's field width, None without a field (h = 1 or widest piece b = 1)
LABEL_R = 1.5          # field corners
LABEL_UC = 0.5         # undercut under each end lip
LABEL_KEY = 2.0        # undercut stops this far from the field's top and bottom edge (clear of the corner arcs)
LABEL_CL = _p("LABEL_CL", 0.15)   # printed label: play per side in the field
LABEL_T = LABEL_D - 0.1   # label plate: its face stays 0.1 below the front face
LABEL_TXT = 0.8        # raised letters (4 layers of 0.2)
LABEL_CAP, LABEL_CAP_MIN = 7.0, 4.0   # cap height of the text: at most / warn below (long text shrinks to fit)
LABEL_PAD = 2.5        # text to the label ends
LABEL_GAP = 4.0        # labels on the print bed: gap between them
STICKER_CL = 0.5       # paper sticker: this much smaller than the field per side
SHEET = (210.0, 297.0, 10.0, 3.0)   # sticker sheet: A4 portrait, margin, gap between stickers
FIN_T, FIN_H = 1.2, 8.0  # Gridfinity-Anschlagleisten, wenn seitlich ≥ 3 mm Reserve
def drawer_wall(b): return 1.2 if b == 1 else 1.6
def drawer_floor(b, M, plate=False): return 1.2 if b * M <= 8 or plate else 1.6   # printed-in baseplate: its grid stiffens the floor

# ---------- Rausfallsicherung + Kippschutz (Nut im Gehäuse, Nase an der Schublade) ----------
NUT_Z = 12.0           # Nutmitte über Gehäuse-Bodenoberkante – für alle h gleich
NUT_H = 7.0
NUT_D = 0.9            # Nuttiefe in der Seitenwand
NUT_STOP = 4.0         # links: Nut endet 4 mm hinter der Front = Anschlag; rechts: Nut läuft durch
NOSE_H = 5.0
NOSE_OUT = C_SIDE + NUT_D - 0.15   # 1,10 ab Schubladenwand → 0,75 Eingriff, 0,15 Luft am Nutgrund
NOSE_Y = 10.0          # Nasenmitte vor der Schubladen-Rückseite
FINGER_T = _p("FINGER_T", 1.0)    # Federzunge, unten angebunden, oben frei
FINGER_W = 10.0
FINGER_TOP = NUT_Z + NOSE_H / 2 + 1.5
FINGER_SLIT = 0.6
# Beide Nasen sitzen auf Federzungen: links Anschlag + Raste, rechts nur Raste (Nut vorn offen → Herausnehmen bleibt einhändig)

# ---------- Zuhaltung geschlossen ----------
# Standard: Rastbuckel in beiden Nuten direkt vor der Nase in Schließstellung (bidirektional, 40°-Flanken).
DETENT_H = _p("DETENT_H", 0.3)    # Buckelhöhe → Zungenweg (v3.1 mit 0,5 in PLA zu stramm: mit Fronten darüber kaum zu öffnen)
DETENT_FLANK = 40.0    # Flankenwinkel zur Zugrichtung
DETENT_GAP = 0.3       # Abstand Nase ↔ Buckel geschlossen
E_MOD = _p("E_MOD", 3000.0)       # N/mm² PLA (Probedruck v3.1); PETG ≈ 2000
MATERIALS = {"PLA": (3000.0, 1.24), "PETG": (2000.0, 1.27), "ABS": (2200.0, 1.04), "ASA": (2100.0, 1.07)}   # E-Modul N/mm², Dichte g/cm³
# Vorgeschriebene Druckeinstellungen – Grundlage der Filament-Schätzung (eine Druckzeit lässt sich nicht seriös schätzen).
# The estimate slices every part per layer with these settings (web/src/checks.ts `filled`): walls and skins solid, the rest infill.
PRINT_SETTINGS = dict(nozzle=0.4, layer=0.2, line_width=0.45, walls=3, top_layers=5, bottom_layers=4, infill=0.15, pattern="gyroid")


MAG_PAIR_N = 4.5                   # N je Magnetpaar bei MAG_DIST ≈ 1,7 mm – ANNAHME, im Probedruck messen
STRAIN_WARN, STRAIN_MAX = 0.012, 0.02   # Federzunge: Warnung ab 1,2 %, Fehler ab 2 %
DETENT_WARN = 2.0                  # N – darunter können Schubladen beim Rütteln aufgehen
MU = 0.3               # Reibung Kunststoff/Kunststoff
# Option: zwei Magnet-Paare je Schublade, links neben dem linken und rechts neben dem rechten Schlitz.
# Beide Magnete werden von oben in einen Schacht eingeworfen und fallen auf ihre Höhe. Die Anziehung drückt sie
# gegen eine geschlossene Wand – nichts muss eingepresst oder geklebt werden.
# Schublade: Schacht in einem Klotz HINTER der Rückwand (Gridfinity-Raum bleibt frei), steht beim Druck senkrecht.
# Gehäuse: Schacht in der Schlitz-Leiste, offen an der Gehäuseoberseite (das Gehäuse darüber deckt ihn ab).
MAG_D, MAG_T = 6.0, 3.0        # Ø6 × 3 Neodym N52
MAG_SLOT_W = _p("MAG_SLOT_W", 6.3)   # Schachtbreite: Magnet fällt frei hinein
MAG_SLOT_T = (MAG_T + 0.4, MAG_T + 0.2)   # Schachtdicke Gehäuse (liegt im Druck, Brücke darf durchhängen) / Schublade (steht)
MAG_WALL = 0.6                 # Wand zwischen Magnet und Luftspalt
MAG_FLOOR = 0.8                # Gehäuse: Boden hinter dem Schacht (Bettseite)
MAG_X_OFF = 16.0               # Magnetmitte neben der Schlitzmitte (Schlitz reicht bis 10,15)
MAG_Z = 9.0                    # Magnetmitte über Gehäuse-Bodenoberkante – für alle h gleich
MAG_GAP = _p("MAG_GAP", 0.5)   # Luftspalt geschlossen zwischen Klotz und Tasche
MAG_BLOCK_W = 10.0             # Klotzbreite an der Schubladenrückwand
MAG_SKIN = 0.6                 # Schublade: Wand zwischen Schacht und Innenraum (Teil der Rückwand)
MAG_RECESS_Y = MAG_FLOOR + MAG_SLOT_T[0] + MAG_WALL   # Rückfläche der Tasche im Gehäuse (y)
MAG_BLOCK_Y = MAG_RECESS_Y + MAG_GAP                  # Rückfläche des Klotzes (y, Schublade geschlossen)
MAG_DIST = 2 * MAG_WALL + MAG_GAP                     # Abstand Magnet ↔ Magnet geschlossen
MAG_POLARITY = "test with two magnets that each pair attracts; use the same orientation in every module if drawers should swap between cases"

# ---------- Multiconnect ----------
MC_SLOT_TOP = 4.0      # Schlitzende unter Oberkante
MC_CENTER = 10.15      # Connector-Mitte unter Schlitzende
MC_RAMP = 25.0
MC_RAMP_R = 10.75
MC_SLOT_ADJ = _p("MC_SLOT_ADJ", 0.0)   # Schlitzbreite ± je Seite (Probedruck)
SLOT_DEPTH = 4.15                      # Schlitztiefe (Kopfraum), gemessen
RAMP_R = _p("RAMP_R", 10.45)           # On-Ramp: Connector-Kopf 10,15 + Einführluft
MC_SAG = _p("MC_SAG", 0.3)             # Kopfraum tiefer: die Schlitzdecke ist im Druck eine Brücke und hängt durch (v3.1 ging nicht auf)
MC_LEAD = (1.0, 4.0)                   # Einführung an der offenen Schlitzunterkante (h ≤ 2): 1 mm tiefer, läuft über 4 mm aus


# ---------- Case panels: top and floor carry little between the solid strips ----------
# Solid strips stay where something works: along the side walls (flange of the cantilever), on every B centre
# (stacking rib, glide strip, groove), around case joints (dovetails), at the back (slot bands, magnets) and the front.
# "light": the fields between them are thinned from the inside to PANEL_T – closed, looks the same from outside.
# "truss": the floor fields are opened with 45° diamonds (prints standing without overhang); "truss_top" opens the top
# fields too – only for cases with another case on top (dust). The rest stays "light".
PANELS = ("solid", "light", "truss", "truss_top")
PANEL_T = 3 * PRINT_SETTINGS["line_width"]   # thinned field: three clean perimeters (1.35)
PANEL_EDGE = T_SIDE + 5.0       # solid strip from the outer side face
PANEL_SPINE = 13.0              # solid strip on each B centre (groove 8.4 + 2 × 2.3)
PANEL_SEAM = JOINT_L[1] + JOINT_CL + 2.5   # solid half-width around a case joint (large dovetail)
PANEL_BACK = T_BACK_BAND + 3.5  # solid zone at the back (slot bands, magnet slots)
PANEL_FRONT = 6.0               # solid zone at the front edge
PANEL_MIN = 6.0                 # narrower fields stay solid
TRUSS_W = 2.5                   # diamond strut width (horizontal section in print: 2.5·√2 = 3.5)
TRUSS_PITCH = 20.0              # target diamond pitch across a field
TRUSS_FIELD_MIN = 15.0          # narrower fields (b = 1, edge and joint fields) stay closed: one diamond size everywhere


def panel_fields(c):
    """x intervals (from the case's left outer face) of the thin/open panel fields, and their y range."""
    W = c["W"]; solid = [(0.0, PANEL_EDGE), (W - PANEL_EDGE, W)]
    solid += [(W / 2 + xs - PANEL_SPINE / 2, W / 2 + xs + PANEL_SPINE / 2) for xs in c["slots"]]
    solid += [(sum(c["case_pieces"][:k + 1]) * B_UNIT - PANEL_SEAM, sum(c["case_pieces"][:k + 1]) * B_UNIT + PANEL_SEAM) for k in range(len(c["case_pieces"]) - 1)]
    fields, x = [], 0.0
    for a, b in sorted(solid):
        if a - x >= PANEL_MIN: fields.append((x, a))
        x = max(x, b)
    return fields, (PANEL_BACK, c["D"] - PANEL_FRONT)


def truss_holes(xa, xb, ya, yb):
    """45° diamonds filling one field: [(x, y) polygon], half diamonds against the side strips; rows only where a full
    diamond fits in y, so no hole is ever cut flat at the top (would be a bridge when the case prints on its back)."""
    if xb - xa < TRUSS_FIELD_MIN: return []
    n = max(1, round((xb - xa) / TRUSS_PITCH)); px = (xb - xa) / n
    a = (px - TRUSS_W * math.sqrt(2)) / 2
    if yb - ya < 2 * a: return []
    m = int((yb - ya - 2 * a) // (px / 2)) + 1
    y0 = ya + a + (yb - ya - 2 * a - (m - 1) * px / 2) / 2
    out = []
    for j in range(m):
        y = y0 + j * px / 2
        for i in range(n + 1 if j % 2 == 0 else n):
            x = xa + i * px + (px / 2 if j % 2 else 0)
            if j % 2 == 0 and i == 0: out.append([(x, y - a), (x + a, y), (x, y + a)])
            elif j % 2 == 0 and i == n: out.append([(x, y - a), (x, y + a), (x - a, y)])
            else: out.append([(x, y - a), (x + a, y), (x, y + a), (x - a, y)])
    return out


def bed_rot(x, y):
    """Drehung um z für ein x × y-Teil auf dem quadratischen Bett: 0 gerade, 45 diagonal, None passt nicht.
    Diagonal braucht ein Rechteck a × b genau (a + b)/√2 je Achse – für ein Quadrat sind 0° oder 45° immer die beste Lage."""
    if max(x, y) <= BED_LIM + 1e-9: return 0
    if (x + y) / math.sqrt(2) <= BED_LIM + 1e-9: return 45
    return None


def _prints(b, h, M, pieces):
    """Druckbauraum je Stück (x, y, z auf dem Bett, vor der Drehung um z); Zinken ragen bis zu `tab` über die Stoßlinie."""
    H, D = h * H_UNIT, GF * M + DEPTH_ADD
    dr_d = D - T_BACK_BAND - C_REAR
    tab = JOINT_L[1] if len(pieces) > 1 else 0.0
    return ([(p * B_UNIT + tab, H, D) for p in pieces],
            [(p * B_UNIT - REVEAL / 2 + tab, dr_d + FRONT_T + GRIP_OUT, H - REVEAL) for p in pieces])


def _on_bed(parts): return all(bed_rot(x, y) is not None and z <= Z_MAX for x, y, z in parts)


def split(b, h, M, part):
    """Stücke in B-Einheiten (links → rechts) für part "case" oder "drawer": ein Stück, wenn es einteilig aufs Bett passt
    (gerade oder diagonal), sonst zwei, das breitere links. Gehäuse und Schublade teilen unabhängig – das Gehäuse
    (b × h) passt diagonal viel öfter als die Schublade (b × M)."""
    if b == 1 or _on_bed(_prints(b, h, M, [b])[part == "drawer"]): return [b]
    return [math.ceil(b / 2), b // 2]


def grip_xs(W, pieces):
    """x der Griffmitten ab Modulkante links: einer mittig; liefe ein Stoß durch den Griff, je Stück einer mittig auf dessen Front."""
    seam = [sum(pieces[:k + 1]) * B_UNIT for k in range(len(pieces) - 1)]
    if all(abs(W / 2 - s) >= GRIP_W / 2 + GRIP_SEAM for s in seam):
        return [W / 2]
    bounds = [REVEAL / 2] + seam + [W - REVEAL / 2]
    return [(bounds[k] + bounds[k + 1]) / 2 for k in range(len(pieces))]


def case(b, h, M):
    W, H = b * B_UNIT, h * H_UNIT
    tw, tf = drawer_wall(b), drawer_floor(b, M)
    D = GF * M + DEPTH_ADD
    dr_d = D - T_BACK_BAND - C_REAR          # Schubladenkörper bis zur Gehäusefront, Front sitzt davor
    dr_inner_d = dr_d - tw
    inner_w, inner_h = W - 2 * T_SIDE, H - T_TOP - T_BOT
    dr_w, dr_h = inner_w - 2 * C_SIDE, inner_h - C_TOP - GLIDE_H
    dr_inner_w = dr_w - 2 * tw
    n_gf_w = int((dr_inner_w - GF_CLEAR) // GF)
    spare = dr_inner_w - (GF * n_gf_w + GF_CLEAR)
    floor_top = T_BOT + GLIDE_H + tf
    bin_room = (H - T_TOP) - C_BIN_TOP - floor_top
    slots = [-W / 2 + MC_PITCH / 2 + MC_PITCH * i for i in range(b)]
    z_conn = H - MC_SLOT_TOP - MC_CENTER
    ramp = h >= 3                        # h ≤ 2: Schlitz unten offen statt On-Ramp
    pieces, case_pieces = split(b, h, M, "drawer"), split(b, h, M, "case")   # pieces = Schublade (Griffe, Front)
    case_print, drawer_print = _prints(b, h, M, case_pieces)[0], _prints(b, h, M, pieces)[1]
    return dict(b=b, h=h, M=M, W=W, H=H, D=D, inner_w=inner_w, inner_h=inner_h,
                dr_w=dr_w, dr_h=dr_h, dr_d=dr_d, dr_inner_w=dr_inner_w, dr_inner_d=dr_inner_d,
                tw=tw, tf=tf, n_gf=(n_gf_w, M), spare=spare, fins=spare >= 3.0,
                bin_room=bin_room, slots=slots, z_conn=z_conn, ramp=ramp,
                z_ramp=z_conn - MC_RAMP if ramp else None,
                travel=dr_d - NOSE_Y - NOSE_H / 2 - NUT_STOP,
                front=(W - REVEAL, H - REVEAL), pieces=pieces, label=label_w(pieces[0]) if h >= 2 and pieces[0] >= 2 else None, case_pieces=case_pieces,
                case_print=case_print, drawer_print=drawer_print,
                case_rot=[bed_rot(x, y) for x, y, _ in case_print], drawer_rot=[bed_rot(x, y) for x, y, _ in drawer_print],
                grips=grip_xs(W, pieces))


def split_from():
    """Ab welcher Breite Gehäuse bzw. Schublade zweiteilig werden, je Höhe und Tiefe ("hxM" → b; > B_CAP = nie)."""
    return {part: {f"{h}x{M}": next((b for b in range(2, B_CAP + 1) if len(split(b, h, M, part)) > 1), B_CAP + 1)
                   for h in range(1, H_CAP + 1) for M in range(2, M_CAP + 1)} for part in ("case", "drawer")}


def bin_fit(room):
    """Größte Gridfinity-Höhe u, die passt: (ohne Rand, mit Stapelrand) mit Baseplate."""
    r = room - GF_PLATE_LIFT
    return int(r // 7), int((r - 4.4) // 7)


def fits_bed(c):
    return dict(case=_on_bed(c["case_print"]), drawer=_on_bed(c["drawer_print"]))


def _largest(ok, lo, cap):
    n = lo - 1
    for v in range(lo, cap + 1):
        if not ok(v): break
        n = v
    return n


def _fits(c): return all(fits_bed(c).values())


# Druckergrenzen – aus dem Druckerprofil berechnet, nie fest eintragen
B_MAX = _largest(lambda b: _fits(case(b, 1, 2)), 1, B_CAP)
# every width must fit, not only b = 1: a b = 1 drawer may still fit diagonally where the 2-unit pieces of a split one do not
H_MAX = _largest(lambda h: all(_fits(case(b, h, 2)) for b in range(1, B_MAX + 1)), 1, H_CAP)
M_MAX = _largest(lambda M: all(_fits(case(b, 1, M)) for b in range(1, B_MAX + 1)), 2, M_CAP)


def finger_strain():
    """Biegedehnung der Federzunge ε = 1,5·t·δ/L² bei 1,0 mm Weg."""
    L = FINGER_TOP - (T_BOT + GLIDE_H + 1.6)
    return 1.5 * FINGER_T * 1.0 / L ** 2


def check():
    for b in range(1, B_MAX + 1):
        for h in range(1, H_MAX + 1):
            for M in range(2, M_MAX + 1):
                c = case(b, h, M)
                assert c["n_gf"][0] >= b, (b, h, M)                      # b Felder passen immer
                assert c["dr_h"] > FINGER_TOP + 1, (b, h, M)             # Federzunge passt auch bei h=1
                assert c["z_conn"] - 10.15 >= 0                           # Connector liegt im Gehäuse
                if c["ramp"]: assert c["z_ramp"] - MC_RAMP_R >= 0.5
                assert c["travel"] > 0.8 * c["dr_inner_d"]                # ≥ 80 % Auszug
                assert c["dr_inner_d"] >= GF * M + GF_CLEAR                 # Gridfinity-Tiefe passt
                assert c["D"] == case(1, h, M)["D"]                         # gleiche Tiefe für jede Breite
                assert GRIP_Z + R_FRONT_EDGE + 0.3 <= c["front"][1]           # Griff passt auch bei h=1 (unter der Kantenrundung)
                assert all(abs(x - s) >= GRIP_W / 2 + GRIP_SEAM - 1e-9 for x in c["grips"] for s in [sum(c["pieces"][:k + 1]) * B_UNIT for k in range(len(c["pieces"]) - 1)])   # nie über den Stoß
                if c["label"]: assert c["front"][1] - 4 - LABEL_H >= GRIP_Z + 3   # Etikett oben, Griff unten
                if c["label"]: assert c["label"] + 12 <= c["pieces"][0] * B_UNIT - REVEAL / 2   # label field on the widest piece, 6 mm margin
                f = fits_bed(c); assert f["case"] and f["drawer"], (b, h, M, c["case_print"], c["drawer_print"])
    # Stoß: kleine Schwalbe passt in Front und Pfosten, große in den Boden-Raster
    assert JOINT_L[0] + 2 * JOINT_L[1] < JOINT_PITCH / 2              # Zinken links/rechts überschneiden sich nicht
    # Additivität: Raster ist linear, also kein Restmaß
    assert case(1, 1, 4)["W"] * 2 == case(2, 1, 4)["W"] and case(1, 1, 4)["H"] * 4 == case(1, 4, 4)["H"]
    # Federzunge: Biegedehnung ε = 1,5·t·δ/L² bei 1,0 mm Weg
    assert B_MAX >= 1 and H_MAX >= 1 and M_MAX >= 2, "Drucker zu klein für das kleinste Modul"
    eps = finger_strain()
    assert eps < STRAIN_MAX, eps
    assert MAG_Z + MAG_D / 2 + 1.5 < case(1, 1, 2)["dr_h"]         # Magnetklotz passt auch bei h=1
    yb = T_BACK_BAND + C_REAR                                        # Schubladenrückwand außen (geschlossen)
    assert MAG_BLOCK_Y + MAG_WALL + MAG_SLOT_T[1] + MAG_SKIN <= yb + min(drawer_wall(1), drawer_wall(2)) + 1e-9   # Schacht in Klotz + Rückwand
    assert MAG_BLOCK_Y < T_BACK_BAND - 0.5                          # Klotz greift in die Tasche
    assert MAG_X_OFF - MAG_SLOT_W / 2 - 1.5 > 10.15 + MC_SLOT_ADJ   # Schacht trifft den Schlitz nicht
    assert MAG_X_OFF - MAG_BLOCK_W / 2 - 0.5 > 10.15 + MC_SLOT_ADJ + 0.3   # Tasche trifft den Schlitz nicht (v3.1: Leiste ragte in den Kopfraum)
    assert MAG_X_OFF - MAG_SLOT_W / 2 > BAND_W / 2 - 0.3 - MAG_SLOT_W  # Schacht liegt in Leiste + Magnetleiste
    assert MAG_X_OFF + MAG_BLOCK_W / 2 <= B_UNIT / 2 - T_SIDE - C_SIDE  # Klotz liegt auch bei b=1 innerhalb der Schubladenbreite
    assert SLOT_DEPTH + MC_SAG + MC_LEAD[0] <= T_BACK_BAND - 0.8    # Schlitz + Durchhang + Einführung lassen 0,8 Wand
    assert GRIP_IN <= FRONT_T - 3.0 and GRIP_LIP >= 2.0             # 3 mm Front hinter dem Fingerkanal, Lippe trägt
    assert GRIP_ARCH[1] + 3.0 <= GRIP_H and GRIP_ARCH[0] - 2 * GRIP_ARCH[2] <= 10.0 and GRIP_ARCH[0] + 2 * 6.0 <= GRIP_W   # Hakenfläche über dem Bügel, Brücke ≤ 10, Lippe trägt seitlich
    assert GRIP_W + 2 * 6.0 <= case(1, 1, 2)["front"][0]             # Griff bei b=1 mit 6 mm Rand
    for v in GRIP_PROBE.values():                                     # Griffprobe: passt auf eine h=1-Front, Bügel lässt Hakenfläche über der Öffnung
        g = grip_dims(**v)
        assert g["z"] + R_FRONT_EDGE + 0.3 <= case(1, 1, 2)["front"][1] and (not g["arch"][0] or g["arch"][1] + 3.0 <= g["h"]) and g["gin"] >= 0.3
    assert LABEL_UC > LABEL_CL + 0.2 and LABEL_UC + 0.3 <= LABEL_D - 0.3   # label: ≥ 0.2 engagement per end, undercut stays below the face
    assert LABEL_H - 2 * LABEL_KEY > 2 * LABEL_R and label_strain() < STRAIN_MAX   # undercut on the straight end only; bowing it in does not break it
    assert LABEL_CAP + 2 * 2.0 <= LABEL_H - 2 * LABEL_CL and LABEL_D + LABEL_UC < FRONT_T - GRIP_IN   # text fits the plate; pocket stays clear of the pull channel
    # case panels: the solid strips cover rib, groove and glide strip with ≥ 2 mm, dovetails and slot bands; struts print with ≥ 3 lines
    assert PANEL_SPINE / 2 >= RIB_W0 / 2 + RIB_CL + 2.0 and PANEL_SPINE / 2 >= GLIDE_W / 2 + 2.0 and PANEL_SEAM >= JOINT_L[1] + JOINT_CL + 2.0
    assert PANEL_T < T_TOP < T_BOT and PANEL_EDGE >= max(T_SIDE + 3.0, R_CASE + 2.0) and PANEL_BACK >= T_BACK_BAND + 3.0
    assert TRUSS_W * math.sqrt(2) >= 3 * PRINT_SETTINGS["line_width"]
    for neck, dep in (JOINT_S,):
        assert neck + 2 * dep + 2 * JOINT_CL_S <= min(FRONT_T, POST) - 0.6 + 1e-9
    return eps


def label_strain():
    """Bending strain of the smallest printed label when bowed in: the chord must shorten by both engagements plus 0.2,
    sagitta s = √(3·L·δ/8), curvature κ = 8·s/L², strain ε = κ·t/2 (plate only – the letters are separate islands)."""
    L = label_w(2) - 2 * LABEL_CL; d = 2 * (LABEL_UC - LABEL_CL) + 0.2
    return 8 * math.sqrt(3 * L * d / 8) / L ** 2 * LABEL_T / 2


def detent_force():
    """Kraft zum Öffnen aus der Raste, beide Seiten zusammen [N]: Zungensteifigkeit k = 3EI/L³."""
    L = FINGER_TOP - (T_BOT + GLIDE_H + 1.6)
    k = 3 * E_MOD * (FINGER_W * FINGER_T ** 3 / 12) / L ** 3
    return 2 * k * DETENT_H * math.tan(math.radians(DETENT_FLANK) + math.atan(MU))


# ---------- Schema für den Web-Generator (GENERATOR_UI.md §3) ----------
# Klasse B: id → (Label, Einheit, min, max, Schritt, Kamm-Stufen oder None, Prüfanleitung in testfit/TESTING.md)
FITS = {
    "JOINT_CL": ("Joint, large dovetail", "mm", 0.05, 0.30, 0.01, (0.10, 0.15, 0.20), "Dovetail large"),
    "JOINT_CL_S": ("Joint, small dovetail", "mm", 0.05, 0.35, 0.01, (0.15, 0.20, 0.25), "Dovetail small"),
    "RIB_CL": ("Stacking rib", "mm", 0.05, 0.50, 0.05, (0.15, 0.20, 0.25), "Stacking rib"),
    "C_SIDE": ("Drawer side", "mm", 0.20, 0.60, 0.05, None, "Drawer jams sideways / too much play"),
    "C_TOP": ("Drawer top", "mm", 0.4, 1.2, 0.1, None, None),
    "DETENT_H": ("Detent force", "mm", 0.20, 0.80, 0.05, None, "Detent too stiff / too weak"),
    "FINGER_T": ("Spring finger", "mm", 0.8, 1.4, 0.1, None, "Spring finger too stiff / breaks"),
    "MAG_SLOT_W": ("Magnet slot width", "mm", 6.05, 6.60, 0.05, None, "Magnet sticks in the slot / rattles"),
    "MAG_GAP": ("Magnet air gap", "mm", 0.2, 1.0, 0.1, None, "Magnet force too weak"),
    "MC_SLOT_ADJ": ("Multiconnect slot", "mm", -0.20, 0.20, 0.05, None, "Multiconnect too tight / too loose"),
    "RAMP_R": ("On-ramp", "mm", 10.20, 10.80, 0.05, None, "On-ramp catches"),
    "MC_SAG": ("Slot bridge sag", "mm", 0.0, 0.6, 0.05, None, "Case does not slide onto the connector"),
    "LABEL_CL": ("Printed label", "mm", 0.05, 0.35, 0.05, None, "Label does not snap in / falls out"),
}
PRINTER = {
    "BED": ("Bed (square)", "mm", 150, 600, 5),
    "Z_MAX": ("Build height Z", "mm", 150, 600, 5),
    "BED_MARGIN": ("Margin per side", "mm", 3, 15, 1),
}
# Klasse A: id → (Label, Grund)
CONSTANTS = {
    "B_UNIT": ("Width unit", "Grid unit – changing it breaks interchangeability with every other module."),
    "H_UNIT": ("Height unit", "Matches the 25 mm board grid, so stacked cases always hit the holes."),
    "GF": ("Depth unit", "One Gridfinity cell – bins and baseplates depend on it."),
    "REVEAL": ("Reveal", "The same 3 mm gap between all fronts makes a wall read as one piece."),
    "FRONT_T": ("Front thickness", "All fronts of a row must stand flush."),
    "GRIP_W": ("Finger pull", "Identical on every size and always at the bottom edge, so all pulls of a row line up."),
    "GRIP_OUT": ("Pull projection", "The lip of the hook pull stands this far in front of the front face."),
    "R_CASE": ("Case edge radius", "Stacked cases form an even shadow line."),
    "T_SIDE": ("Case side wall", "Holds the groove of the pull-out stop."),
    "NUT_Z": ("Groove height", "Same for every height, so every drawer fits every case of its size."),
    "MAG_Z": ("Magnet height", "Same position everywhere, so magnets always meet."),
    "MC_PITCH": ("Multiconnect pitch", "One connector on every second board hole."),
    "RIB_W0": ("Stacking rib width", "Cases of any size must interlock."),
}
PRESETS = [("Small parts", 1, 1, 4, "screws, bits"), ("Standard", 2, 2, 4, "2×4 Gridfinity, 6u without lip"),
           ("Tall", 2, 3, 4, "9u with lip"), ("Wide tools", 4, 2, 5, "pliers, wrenches"),
           ("Tool set", 5, 3, 4, "long parts up to 240 mm crosswise")]


def schema():
    g = globals()
    return dict(
        name=NAME, version=VERSION,
        size=dict(b=dict(min=1, max=B_MAX, cap=B_CAP, default=2, unit=B_UNIT, split_from=split_from()),
                  h=dict(min=1, max=H_MAX, cap=H_CAP, default=2, unit=H_UNIT),
                  M=dict(min=2, max=M_MAX, cap=M_CAP, default=4, unit=GF, add=DEPTH_ADD)),
        fits=[dict(id=k, label=l, unit=u, min=a, max=b, step=st, default=_DEFAULTS[k], value=float(_OVR.get(k, _DEFAULTS[k])),
                   comb=list(cb) if cb else None, test=t) for k, (l, u, a, b, st, cb, t) in FITS.items()],
        printer=[dict(id=k, label=l, unit=u, min=a, max=b, step=st, default=_DEFAULTS[k], value=g[k]) for k, (l, u, a, b, st) in PRINTER.items()],
        materials={k: dict(e_mod=e, density=d) for k, (e, d) in MATERIALS.items()},
        estimates=dict(mag_pair_n=MAG_PAIR_N), print_settings=PRINT_SETTINGS,
        constants=[dict(id=k, label=l, value=g[k], reason=why) for k, (l, why) in CONSTANTS.items()],
        presets=[dict(name=n, b=b, h=h, M=M, use=u) for n, b, h, M, u in PRESETS],
        gf_plate=dict(top=GF_BP_TOP), panels=dict(modes=PANELS, t=PANEL_T),
        label=dict(h=LABEL_H, d=LABEL_D, w=LABEL_W, cap=LABEL_CAP, cap_min=LABEL_CAP_MIN, txt=LABEL_TXT, sticker_cl=STICKER_CL),
        limits=dict(B_MAX=B_MAX, H_MAX=H_MAX, M_MAX=M_MAX, SPLIT_B=SPLIT_B, BED_LIM=BED_LIM, Z_MAX=Z_MAX),
        thresholds=dict(strain_warn=STRAIN_WARN, strain_max=STRAIN_MAX, detent_warn=DETENT_WARN, bed_warn=0.95),
        magnets=dict(d=MAG_D, t=MAG_T, polarity=MAG_POLARITY),
    )


if __name__ == "__main__":
    if "--schema" in sys.argv:
        print(json.dumps(schema(), indent=1, ensure_ascii=False)); sys.exit()
    eps = check()
    print(f"Alle Regeln OK (b ≤ {B_MAX}, h ≤ {H_MAX}, M ≤ {M_MAX} passen auf {BED:.0f}er Bett) · Federzunge ε = {eps*100:.2f} %")
    print(f"Raste geschlossen: {detent_force():.1f} N Öffnungskraft (E = {E_MOD:.0f}) – hält bis ca. {detent_force() / 9.81:.2f} kg·g Beschleunigung\n")
    print("Höhe h | außen | Bin-Raum | Gridfinity max u (ohne Rand / mit Rand, inkl. Baseplate)")
    for h in range(1, 9):
        c = case(2, h, 4); u0, u1 = bin_fit(c["bin_room"])
        print(f"  {h}    | {c['H']:5.0f} | {c['bin_room']:6.1f}   | {u0:2d}u / {u1:2d}u")
    print("\nBreite b | außen | Schublade innen | GF-Felder | Reserve | Stücke G/S | größtes Druckteil")
    for b in range(1, B_MAX + 1):
        c = case(b, 2, 5); big = max(max(p[0], p[1]) for p in c["case_print"] + c["drawer_print"])
        print(f"  {b}      | {c['W']:5.0f} | {c['dr_inner_w']:6.1f}          | {c['n_gf'][0]}         | {c['spare']:5.1f}   | {'+'.join(map(str, c['case_pieces'])) + '/' + '+'.join(map(str, c['pieces'])):6s} | {big:5.1f}")
    print("\nTiefe M | Gehäusetiefe (= Druckhöhe) | Schublade innen | Auszug")
    for M in range(2, M_MAX + 2):
        c = case(4, 4, M); f = fits_bed(c)
        print(f"  {M}     | {c['D']:6.1f} {'' if f['case'] else '✗ zu hoch'}        | {c['dr_inner_d']:6.1f}          | {c['travel']:5.0f}")
