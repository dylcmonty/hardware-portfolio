#!/usr/bin/env python3
"""Parametric low-profile keycap for the Gateron KS-33 (Low Profile 2.0) switch.

The cap never leaves the switch's own 15.00 x 15.00 mm outline. Its skirt hangs
beside the stem at rest and slides down the narrow channel between the clear
top cover (13.75 wide) and the 15.00 outline when the key is pressed.

Cap coordinates: z = 0 is the flat underside of the top plate, +z is up
(toward the finger). Units are millimetres.

Usage: keycap.py <output_dir>
"""
import math
import struct
import sys
import json

# ----------------------------------------------------------------------------
# Parameters
# ----------------------------------------------------------------------------
P = dict(
    cap_w=15.00,        # outer width and depth: equals the switch outline, never more
    r_out=0.90,         # outer corner radius (switch outline corner is about 0.8)
    plate_t=1.50,       # top plate thickness
    top_chamfer=0.40,   # 45 degree chamfer on the top edge
    wall=0.45,          # skirt wall thickness (one FDM perimeter)
    skirt=1.90,         # skirt length below the plate underside
    root_chamfer=0.40,  # reinforcing chamfer where the skirt meets the plate
    standoff=0.50,      # plate underside sits this far above the stem top
    pad_w=8.80,         # seat pad that rests on the stem top (stem is 9.7 x 4.75)
    pad_d=4.00,
    pad_r=0.50,
    post_d=5.40,        # post diameter; the stem's dust-wall bore is 5.70
    insert=2.60,        # how far the post goes into the bore (bore is about 2.95 deep)
    post_chamfer=0.20,  # lead-in chamfer on the post end
    slot_len=4.30,      # cross slot length (stem cross is 4.00 +0.05/-0.10)
    slot_w_x=1.18,      # slot width for the bar that is 1.10 thick
    slot_w_y=1.36,      # slot width for the bar that is 1.28 thick
    slot_chamfer=0.15,  # lead-in chamfer at the slot mouth
    arc_n=8,            # segments per rounded corner
)

# Switch data used for the clearance checks (z = 0 at the top of the raised
# collar around the stem opening, +z up).
SW = dict(
    stem_rest=3.05,     # stem top above the collar at rest (drawing: 3.04 to 3.07)
    travel_nom=3.00,
    travel_max=3.20,
    cover_top=-0.17,    # main top surface of the clear cover (0.30 below the collar, less a small rib)
    floor=-2.50,        # highest surface in the channel around the cover (flange and rim: 2.54)
    outline=15.00,
    collar_hw=5.50, collar_hd=2.92, collar_r=3.90,
    stem_hw=4.70, stem_hd=2.27, stem_r=3.19,
    # cover side profile: (depth below collar top, half width). Worst of the
    # front and side views, measured from the 5:2 drawing. Base is 13.75 stated.
    cover_profile=[(0.30, 6.48), (0.53, 6.53), (0.73, 6.58), (0.93, 6.61), (1.13, 6.64),
                   (1.33, 6.67), (1.53, 6.70), (1.73, 6.75), (1.93, 6.90), (2.13, 6.95),
                   (2.50, 6.95)],
)


# ----------------------------------------------------------------------------
# 2D helpers
# ----------------------------------------------------------------------------
def rounded_square(w, h, r, n):
    """CCW loop starting at the middle of the right side. Same n => same indexing."""
    hw, hh = w / 2.0, h / 2.0
    pts = []
    corners = [(hw - r, hh - r, 0.0), (-(hw - r), hh - r, 90.0),
               (-(hw - r), -(hh - r), 180.0), (hw - r, -(hh - r), 270.0)]
    mids = [(hw, 0.0), (0.0, hh), (-hw, 0.0), (0.0, -hh)]
    for k in range(4):
        pts.append(mids[k])
        cx, cy, a0 = corners[k]
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def cross_loop(half_len, a, b):
    """CCW cross. a = half thickness of the bar along x, b = of the bar along y."""
    L = half_len
    return [(L, 0), (L, a), (b, a), (b, L), (0, L), (-b, L), (-b, a), (-L, a),
            (-L, 0), (-L, -a), (-b, -a), (-b, -L), (0, -L), (b, -L), (b, -a), (L, -a)]


def arc(r, a0, a1, n):
    return [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def area2(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def poly_area(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1]
                     for i in range(len(p)))


def earclip(poly):
    """Triangulate a simple CCW polygon. Returns triangles as coordinate triples."""
    pts = [tuple(p) for p in poly]
    assert poly_area(pts) > 0, "polygon must be counter-clockwise"
    idx = list(range(len(pts)))
    out = []
    eps = 1e-10
    while len(idx) > 3:
        m = len(idx)
        for k in range(m):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if area2(a, b, c) <= eps:
                continue
            blocked = False
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                q = pts[j]
                if area2(a, b, q) >= -eps and area2(b, c, q) >= -eps and area2(c, a, q) >= -eps:
                    blocked = True
                    break
            if not blocked:
                out.append((a, b, c))
                idx.pop(k)
                break
        else:
            raise RuntimeError("ear clipping failed")
    out.append((pts[idx[0]], pts[idx[1]], pts[idx[2]]))
    got = sum(area2(*t) for t in out) / 2.0
    assert abs(got - poly_area(pts)) < 1e-7, "triangulation area mismatch"
    return out


# ----------------------------------------------------------------------------
# Mesh
# ----------------------------------------------------------------------------
class Mesh:
    def __init__(self):
        self.index = {}
        self.verts = []
        self.tris = []

    def vid(self, p):
        key = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
        if key not in self.index:
            self.index[key] = len(self.verts)
            self.verts.append(key)
        return self.index[key]

    def tri(self, a, b, c):
        ia, ib, ic = self.vid(a), self.vid(b), self.vid(c)
        if len({ia, ib, ic}) == 3:
            self.tris.append((ia, ib, ic))

    def wall(self, top, zt, bot, zb, solid_inside=True):
        """Band between two index-aligned CCW loops. top is the higher loop."""
        n = len(top)
        assert n == len(bot)
        for i in range(n):
            j = (i + 1) % n
            a0, a1 = top[i] + (zt,), top[j] + (zt,)
            b0, b1 = bot[i] + (zb,), bot[j] + (zb,)
            if solid_inside:
                self.tri(b0, b1, a1)
                self.tri(b0, a1, a0)
            else:
                self.tri(b0, a1, b1)
                self.tri(b0, a0, a1)

    def face(self, poly, z, up):
        for a, b, c in earclip(poly):
            if up:
                self.tri(a + (z,), b + (z,), c + (z,))
            else:
                self.tri(a + (z,), c + (z,), b + (z,))

    def strip(self, outer, inner, z, up):
        """Flat ring between two index-aligned CCW loops."""
        n = len(outer)
        assert n == len(inner)
        for i in range(n):
            j = (i + 1) % n
            o0, o1 = outer[i] + (z,), outer[j] + (z,)
            i0, i1 = inner[i] + (z,), inner[j] + (z,)
            if up:
                self.tri(o0, o1, i1)
                self.tri(o0, i1, i0)
            else:
                self.tri(o0, i1, o1)
                self.tri(o0, i0, i1)

    # ---- checks ----
    def check(self):
        edges = {}
        for t in self.tris:
            for k in range(3):
                e = (t[k], t[(k + 1) % 3])
                edges[e] = edges.get(e, 0) + 1
        bad = 0
        for (a, b), c in edges.items():
            if c != 1 or edges.get((b, a), 0) != 1:
                bad += 1
        vol = 0.0
        degenerate = 0
        for t in self.tris:
            a, b, c = (self.verts[i] for i in t)
            vol += (a[0] * (b[1] * c[2] - b[2] * c[1])
                    - a[1] * (b[0] * c[2] - b[2] * c[0])
                    + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            if math.sqrt(nx * nx + ny * ny + nz * nz) < 1e-9:
                degenerate += 1
        V, E, F = len(self.verts), len(edges) // 2, len(self.tris)
        return dict(vertices=V, triangles=F, bad_edges=bad, degenerate=degenerate,
                    euler=V - E + F, volume_mm3=vol)

    def write_stl(self, path, flip_for_print=False):
        """Binary STL. flip_for_print turns the cap top-face-down on z = 0."""
        zs = [v[2] for v in self.verts]
        zmax = max(zs)
        with open(path, "wb") as f:
            f.write(b"KS-33 low profile keycap 1u".ljust(80, b" "))
            f.write(struct.pack("<I", len(self.tris)))
            for t in self.tris:
                a, b, c = (self.verts[i] for i in t)
                if flip_for_print:
                    # rotate 180 degrees about the x axis, then lift onto the bed
                    a, b, c = [(p[0], -p[1], zmax - p[2]) for p in (a, b, c)]
                ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
                vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
                nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
                l = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                f.write(struct.pack("<12fH", nx / l, ny / l, nz / l, *a, *b, *c, 0))


# ----------------------------------------------------------------------------
# Keycap
# ----------------------------------------------------------------------------
def build(p):
    m = Mesh()
    n = p["arc_n"]
    W = p["cap_w"]
    z_top = p["plate_t"]
    z_tch = z_top - p["top_chamfer"]
    z_root = -p["root_chamfer"]
    z_seat = -p["standoff"]
    z_skirt = -p["skirt"]
    z_end = -(p["standoff"] + p["insert"])
    z_pch = z_end + p["post_chamfer"]
    z_sch = z_end + p["slot_chamfer"]

    c = p["top_chamfer"]
    rs_top = rounded_square(W - 2 * c, W - 2 * c, p["r_out"] - c, n)
    rs_out = rounded_square(W, W, p["r_out"], n)
    wi = W - 2 * p["wall"]
    ri = p["r_out"] - p["wall"]
    rs_in = rounded_square(wi, wi, ri, n)
    rc = p["root_chamfer"]
    assert ri - rc > 0.01, "root chamfer too large for the inner corner radius"
    rs_in0 = rounded_square(wi - 2 * rc, wi - 2 * rc, ri - rc, n)

    # 1-3: top face, top chamfer, outer wall
    m.face(rs_top, z_top, up=True)
    m.wall(rs_top, z_top, rs_out, z_tch)
    m.wall(rs_out, z_tch, rs_out, z_skirt)
    # 4: skirt rim
    m.strip(rs_out, rs_in, z_skirt, up=False)
    # 5: inner skirt wall and root chamfer (faces the cavity)
    m.wall(rs_in, z_root, rs_in, z_skirt, solid_inside=False)
    m.wall(rs_in0, 0.0, rs_in, z_root, solid_inside=False)

    # island = seat pad united with the post circle
    R = p["post_d"] / 2.0
    hw, hd, pr = p["pad_w"] / 2.0, p["pad_d"] / 2.0, p["pad_r"]
    assert R > hd and hw - pr > R, "pad and post proportions not supported"
    xi = math.sqrt(R * R - hd * hd)
    t1 = math.atan2(hd, xi)
    n_in, n_bulge = 16, 14
    arc_r = arc(R, -t1, t1, n_in)                       # inside the pad, right
    arc_t = arc(R, t1, math.pi - t1, n_bulge)           # bulges past the pad, top
    arc_l = arc(R, math.pi - t1, math.pi + t1, n_in)    # inside the pad, left
    arc_b = arc(R, math.pi + t1, 2 * math.pi - t1, n_bulge)
    # snap the four shared points
    pTR, pTL, pBL, pBR = (xi, hd), (-xi, hd), (-xi, -hd), (xi, -hd)
    arc_r[0], arc_r[-1] = pBR, pTR
    arc_t[0], arc_t[-1] = pTR, pTL
    arc_l[0], arc_l[-1] = pTL, pBL
    arc_b[0], arc_b[-1] = pBL, pBR
    circle = arc_r[:-1] + arc_t[:-1] + arc_l[:-1] + arc_b[:-1]

    def corner(cx, cy, a0):
        return [(cx + pr * math.cos(math.radians(a0 + 90.0 * i / n)),
                 cy + pr * math.sin(math.radians(a0 + 90.0 * i / n))) for i in range(n + 1)]
    c_tr = corner(hw - pr, hd - pr, 0)
    c_tl = corner(-(hw - pr), hd - pr, 90)
    c_bl = corner(-(hw - pr), -(hd - pr), 180)
    c_br = corner(hw - pr, -(hd - pr), 270)
    # pad outline pieces (CCW direction of the island)
    right_c = c_br + [(hw, 0.0)] + c_tr          # from bottom right, up the right side
    left_c = c_tl + [(-hw, 0.0)] + c_bl          # from top left, down the left side
    island = ([pBR] + right_c + [pTR] + arc_t[1:-1] + [pTL] + left_c + [pBL] + arc_b[1:-1])

    # 6: plate underside between the skirt and the island, cut into two halves at y = 0
    def upper(loop):
        """Part of a CCW loop from its +x axis point to its -x axis point."""
        i0 = max(range(len(loop)), key=lambda i: (abs(loop[i][1]) < 1e-9, loop[i][0]))
        i1 = max(range(len(loop)), key=lambda i: (abs(loop[i][1]) < 1e-9, -loop[i][0]))
        assert abs(loop[i0][1]) < 1e-9 and abs(loop[i1][1]) < 1e-9
        out, i = [], i0
        while True:
            out.append(loop[i])
            if i == i1:
                break
            i = (i + 1) % len(loop)
        return out

    def lower(loop):
        i0 = max(range(len(loop)), key=lambda i: (abs(loop[i][1]) < 1e-9, -loop[i][0]))
        i1 = max(range(len(loop)), key=lambda i: (abs(loop[i][1]) < 1e-9, loop[i][0]))
        out, i = [], i0
        while True:
            out.append(loop[i])
            if i == i1:
                break
            i = (i + 1) % len(loop)
        return out

    def annulus(outer, inner, z, up):
        m.face(upper(outer) + upper(inner)[::-1], z, up)
        m.face(lower(outer) + lower(inner)[::-1], z, up)

    annulus(rs_in0, island, 0.0, up=False)
    # 7: island wall down to the seat plane
    m.wall(island, 0.0, island, z_seat)
    # 8: seat pad faces (the two wings beside the post)
    wing_r = [pBR] + right_c + [pTR] + arc_r[::-1][1:-1]
    wing_l = [pTL] + left_c + [pBL] + arc_l[::-1][1:-1]
    m.face(wing_r, z_seat, up=False)
    m.face(wing_l, z_seat, up=False)
    # 9: post wall and end chamfer
    m.wall(circle, z_seat, circle, z_pch)
    k = (R - p["post_chamfer"]) / R
    circle_end = [(x * k, y * k) for x, y in circle]
    m.wall(circle, z_pch, circle_end, z_end)
    # 10-12: cross slot
    L = p["slot_len"] / 2.0
    a, b = p["slot_w_y"] / 2.0, p["slot_w_x"] / 2.0
    sc = p["slot_chamfer"]
    cross = cross_loop(L, a, b)
    mouth = cross_loop(L + sc, a + sc, b + sc)
    assert L + sc < R - p["post_chamfer"] - 0.1, "slot mouth too close to the post edge"
    annulus(circle_end, mouth, z_end, up=False)
    m.wall(cross, z_seat, cross, z_sch, solid_inside=False)
    m.wall(cross, z_sch, mouth, z_end, solid_inside=False)
    m.face(cross, z_seat, up=False)
    return m


# ----------------------------------------------------------------------------
# Clearance check against the switch
# ----------------------------------------------------------------------------
def clearances(mesh, p, sw):
    import numpy as np
    step = 0.05
    half = sw["outline"] / 2.0 + 0.5
    xs = np.arange(-half, half + 1e-9, step)
    X, Y = np.meshgrid(xs, xs)
    low = np.full(X.shape, np.inf)        # lowest cap surface over each grid point
    V = np.array(mesh.verts)
    for t in mesh.tris:
        a, b, c = V[t[0]], V[t[1]], V[t[2]]
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-12:
            continue
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        i0, i1 = np.searchsorted(xs, x0 - 1e-9), np.searchsorted(xs, x1 + 1e-9)
        j0, j1 = np.searchsorted(xs, y0 - 1e-9), np.searchsorted(xs, y1 + 1e-9)
        if i0 >= i1 or j0 >= j1:
            continue
        xx, yy = X[j0:j1, i0:i1], Y[j0:j1, i0:i1]
        u = ((xx - a[0]) * (c[1] - a[1]) - (yy - a[1]) * (c[0] - a[0])) / d
        v = ((b[0] - a[0]) * (yy - a[1]) - (b[1] - a[1]) * (xx - a[0])) / d
        inside = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        z = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
        sub = low[j0:j1, i0:i1]
        np.minimum(sub, np.where(inside, z, np.inf), out=sub)
    covered = np.isfinite(low)

    # housing height map (z = 0 at the collar top)
    prof = np.array(sw["cover_profile"])
    rho = np.maximum(np.abs(X), np.abs(Y))
    H = np.full(X.shape, sw["floor"])
    side = rho <= prof[-1, 1]
    H[side] = -np.interp(rho[side], prof[:, 1], prof[:, 0])
    H[rho <= prof[0, 1]] = sw["cover_top"]
    collar = ((np.abs(X) <= sw["collar_hw"]) & (np.abs(Y) <= sw["collar_hd"])) | \
             (X * X + Y * Y <= sw["collar_r"] ** 2) | \
             ((np.abs(X) <= 1.9) & (Y <= 0) & (Y >= -4.65))
    H[collar] = 0.0
    stem = ((np.abs(X) <= sw["stem_hw"]) & (np.abs(Y) <= sw["stem_hd"])) | \
           (X * X + Y * Y <= sw["stem_r"] ** 2)
    region = covered & ~stem
    res = {}
    inner_half = p["cap_w"] / 2.0 - p["wall"]
    for name, T in (("rest", 0.0), ("nominal_travel", sw["travel_nom"]),
                    ("max_travel", sw["travel_max"])):
        plate_under = sw["stem_rest"] + p["standoff"] - T   # in switch coordinates
        gap = low + plate_under - H
        skirt_z = plate_under - p["skirt"]
        depth = -skirt_z                                   # skirt rim below the collar top
        if depth > prof[0, 0]:
            d = np.linspace(prof[0, 0], min(depth, prof[-1, 0]), 200)
            side_gap = float((inner_half - np.interp(d, prof[:, 0], prof[:, 1])).min())
        else:
            side_gap = None
        res[name] = dict(
            min_vertical_gap=round(float(gap[region].min()), 3),
            plate_above_collar=round(float(plate_under), 3),
            skirt_rim_above_floor=round(float(skirt_z - sw["floor"]), 3),
            skirt_rim_vs_collar_top=round(float(skirt_z), 3),
            side_gap_skirt_to_cover=None if side_gap is None else round(side_gap, 3),
        )
    half_w = p["cap_w"] / 2.0
    res["side_gap_if_skirt_reached_cover_base"] = round(inner_half - prof[-1, 1], 3)
    res["footprint"] = [float(V[:, 0].max() - V[:, 0].min()), float(V[:, 1].max() - V[:, 1].min())]
    res["height"] = float(V[:, 2].max() - V[:, 2].min())
    res["within_outline"] = bool(V[:, 0].max() <= sw["outline"] / 2 + 1e-9 and
                                 V[:, 1].max() <= sw["outline"] / 2 + 1e-9 and
                                 V[:, 0].min() >= -sw["outline"] / 2 - 1e-9 and
                                 V[:, 1].min() >= -sw["outline"] / 2 - 1e-9)
    # the pad and post must stay inside the moving stem footprint
    under = covered & (low < -1e-6) & (np.abs(X) < half_w - p["wall"] - p["root_chamfer"] - 0.02) \
        & (np.abs(Y) < half_w - p["wall"] - p["root_chamfer"] - 0.02)
    res["pad_inside_stem"] = bool(np.all(stem[under]))
    return res


if __name__ == "__main__":
    out = sys.argv[1]
    mesh = build(P)
    rep = mesh.check()
    rep["clearance"] = clearances(mesh, P, SW)
    rep["mass_g_pla"] = rep["volume_mm3"] * 1.24e-3
    mesh.write_stl(out + "/KS-33_keycap_1u.stl", flip_for_print=True)
    with open(out + "/report.json", "w") as f:
        json.dump(dict(params=P, switch=SW, report=rep), f, indent=1)
    print(json.dumps(rep, indent=1))
