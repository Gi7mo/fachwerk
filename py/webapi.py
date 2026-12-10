"""Bridge between the web generator and the Python sources (system.py, parts.py) running in Pyodide.

Every function returns JSON. Numbers are never computed in the browser – only here, from system.py.
"""
import importlib, json, os
import system, sc_script, parts, labels


def configure(overrides_json):
    """Apply a printer profile (class B overrides), reload everything that depends on it, run the rule check."""
    global system, parts, labels
    os.environ["FW_OVERRIDES"] = overrides_json
    system = importlib.reload(system)
    importlib.reload(sc_script)
    labels = importlib.reload(labels)
    parts = importlib.reload(parts)
    try:
        system.check(); err = None
    except AssertionError as e:
        err = str(e) or "a system rule failed"
    return json.dumps(dict(schema=system.schema(), rule_error=err))


def info(b, h, M):
    c = system.case(b, h, M)
    u0, u1 = system.bin_fit(c["bin_room"])
    return json.dumps(dict(case=c, bin_fit=[u0, u1], strain=system.finger_strain(), detent=system.detent_force(),
                           fits=system.fits_bed(c), seams=parts.seams(c, 0.0),
                           fz0=system.T_BOT + system.GLIDE_H, mag_count=2 * len(parts.mag_xs(c, 0.0))))


def job(b, h, M, which, magnets, label, fins=True, plate=False, label_text="", panels="light"):
    j = parts.assembly(b, h, M, which, magnets, label, web=True, fins=fins, plate=plate, label_text=label_text, panels=panels)
    if any(p["part"] == "label" for p in j["prints"]): j["stickers"] = labels.sticker_sheets([dict(text=label_text, b=j["case"]["pieces"][0])])
    return json.dumps(j)


def label_sheet(items_json):
    """Label sheet: all printed labels on as few bed plates as needed, plus the paper sticker pages."""
    items = json.loads(items_json)
    j = labels.label_job(items, web=True)
    j["stickers"] = labels.sticker_sheets(items)
    return json.dumps(j)


def label_preview(items_json):
    return json.dumps(labels.preview(json.loads(items_json)))


def recommend(mode, a, b_, c_, lip, plate):
    """Smallest module for a bin height (mode 'bin': a = u) or an item (mode 'item': a × b_ × c_ mm, longest crosswise)."""
    S = system
    if mode == "bin":
        for h in range(1, S.H_MAX + 1):
            room = S.case(1, h, 2)["bin_room"] - (0 if plate else -S.GF_PLATE_LIFT)
            u0, u1 = S.bin_fit(room)
            if (u1 if lip else u0) >= a: return json.dumps(dict(b=None, h=h, M=None))
        return json.dumps(None)
    L, W = max(a, b_), min(a, b_)
    for M in range(2, S.M_MAX + 1):
        if S.case(1, 1, M)["dr_inner_d"] < W: continue
        for b in range(1, S.B_MAX + 1):
            if S.case(b, 1, M)["dr_inner_w"] < L: continue
            for h in range(1, S.H_MAX + 1):
                if S.case(b, h, M)["bin_room"] >= c_ + 5: return json.dumps(dict(b=b, h=h, M=M))
            break
        break
    return json.dumps(None)
