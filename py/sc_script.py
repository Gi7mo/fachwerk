"""Command-script builder shared by all generators (no numpy – also runs in the browser via Pyodide).

Coordinates as in system.py: x right (seen from the front), y from the board forward, z up.
SolidCraft is right-handed looking from +y, therefore world X = −x.

Two back ends read the same command list:
  * SolidCraft CLI (`solidcraft-cli run x.json`)
  * the web generator (web/src/geometry.ts, Manifold) – it implements exactly the commands used here.
`Script(web=True)` replaces the only feature the web back end cannot do generically (fillet) by `mbd.slab`.
"""
import math


def r(v): return round(float(v), 3)


class Script:
    def __init__(self, web=False): self.c, self.web = [], web
    def add(self, cmd, **p): self.c.append({"command": cmd, "params": p})

    # sketch planes in our own coordinates; extrusion always along +normal
    def sk_xz(self, y):  # front view: (u, v) = (x, z), normal +y
        self.add("sketch.create", plane={"origin": [0, r(y), 0], "x_dir": [-1, 0, 0], "y_dir": [0, 0, 1]})
    def sk_xy(self, z):  # top view: (u, v) = (−x, y), normal +z
        self.add("sketch.create", plane={"origin": [0, 0, r(z)], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
    def sk_yz(self, x):  # side view: (u, v) = (y, z), normal −x
        self.add("sketch.create", plane={"origin": [r(-x), 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]})

    def rrect(self, u0, v0, u1, v1, rad):
        self.add("sketch.rectangle.rounded", p0=[r(min(u0, u1)), r(min(v0, v1))], p1=[r(max(u0, u1)), r(max(v0, v1))], radius=rad)
    def poly(self, pts):
        self.add("sketch.line", points=[[r(u), r(v)] for u, v in pts], closed=True)
    def extrude(self, dist, op=None, target=None, name=None, taper=None):
        """taper: angle in degrees, positive = far end larger (only for a single rounded rectangle – the web back end needs that)."""
        self.add("sketch.finish")
        p = {"distance": r(dist)}
        if taper: p["taper"] = f"{taper} deg"
        if name: p.update(body_name=name, operation="new")    # new body, never fuse with neighbours
        if op: p.update(operation=op, targets=[target])
        self.add("solid.extrude", **p)
    def color(self, body, col): self.add("appearance.assign", bodies=[body], color=col)

    def slab(self, body, x0, z0, x1, z1, y0, t, r_corner, r_edge):
        """Plate in the front view (x0..x1, z0..z1) from y0 to y0+t, corners r_corner, front face edge rounded r_edge; joined to body."""
        if self.web:
            self.add("mbd.slab", target=body, x0=r(x0), x1=r(x1), z0=r(z0), z1=r(z1), y0=r(y0), t=r(t), r_corner=r_corner, r_edge=r_edge)
            return
        self.sk_xz(y0); self.rrect(x0, z0, x1, z1, r_corner); self.extrude(t, "join", body)
        yf, xm, zm = y0 + t, (x0 + x1) / 2, (z0 + z1) / 2
        self.add("solid.fillet", body=body, radius=r_edge, fit="reduce",
                 edges=[[r(-xm), r(yf), r(z1)], [r(-xm), r(yf), r(z0)], [r(-x0), r(yf), r(zm)], [r(-x1), r(yf), r(zm)]])
