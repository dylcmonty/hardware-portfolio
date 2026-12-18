#!/usr/bin/env python3
"""Minimum chassis for the C keyboard (rev 3 PCB): a 3D-printable tray.

The PCB sits on screw bosses and support posts inside a tray whose walls stop
flush with the top of the PCB. Outside size stays within A5 (210 x 148 mm).
Switches are soldered straight to the PCB; there is no switch plate.

STL frame: x to the right, y away from you (toward the top key row), z up.
z = 0 is the bottom of the tray. Units are millimetres.

Usage: tray.py <C.kicad_pcb> <C.kicad_pcb.model.json> <output_dir>
"""
import math
import struct
import sys
import json
import numpy as np
from scipy.spatial import Delaunay

# ----------------------------------------------------------------------------
# Parameters
# ----------------------------------------------------------------------------
P = dict(
    board=(50.1, 19.62, 254.7, 162.22),   # PCB outline in KiCad coordinates (x1, y1, x2, y2)
    board_r=1.0,          # PCB corner radius
    gap=0.5,              # PCB edge to inner wall
    wall=2.0,             # wall thickness
    floor=2.0,            # floor thickness
    stand=3.5,            # floor top to PCB underside (room for diodes and solder joints)
    pcb_t=1.6,            # PCB thickness; the wall top is flush with the PCB top
    boss_d=4.8,           # screw boss diameter
    pilot_d=1.7,          # pilot hole for an M2 self-tapping screw (3.2 for M2 heat-set inserts)
    pilot_floor=0.8,      # material left under the pilot hole
    post_d=3.0,           # support post diameter
    clear=1.0,            # post edge to any solder joint, hole or diode body
    arc_n=12,             # segments per 90 degree outline corner
    circle_n=48,          # segments per boss or post circle
    pilot_n=24,
    seg_max=0.8,          # longest straight boundary segment (keeps the floor mesh conforming)
)
A5 = (210.0, 148.0)

# Target spots for support posts, KiCad coordinates. Each is checked against the
# PCB's underside before it is used.
COL_X = [63.5 + 17.78 * c for c in range(11)]
ROW_Y = [33.02 + 20.32 * r for r in range(4)]
POST_TARGETS = (
    [(COL_X[c] + 8.89, ROW_Y[0] + 10.16) for c in (0, 2, 4, 6, 8)] +
    [(COL_X[c] + 8.89, ROW_Y[1] + 10.16) for c in (1, 3, 5, 7, 9)] +
    [(COL_X[c] + 8.89, ROW_Y[2] + 10.16) for c in (0, 2, 4, 6, 8)] +
    [(53.1, 56.9), (53.1, 91.0), (53.1, 125.0),               # left margin
     (252.7, ROW_Y[0] + 10.16), (252.7, ROW_Y[2] + 10.16),   # right margin, between diode pads
     (66.0, 136.0), (110.0, 127.0), (140.0, 146.0), (180.0, 146.0), (228.0, 152.0)]  # chin
)


# ----------------------------------------------------------------------------
# PCB underside: holes, pads (solder joints) and diode bodies
# ----------------------------------------------------------------------------
def tokenize(text):
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c in '()':
            out.append(c); i += 1
        elif c.isspace():
            i += 1
        elif c == '"':
            j = i + 1
            while text[j] != '"':
                j += 2 if text[j] == '\\' else 1
            out.append(('S', text[i + 1:j])); i = j + 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in '()':
                j += 1
            out.append(text[i:j]); i = j
    return out


def parse(text):
    stack, cur = [], []
    for t in tokenize(text):
        if t == '(':
            stack.append(cur); cur = []
        elif t == ')':
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t)
    return cur[0]


def kids(n, name):
    return [c for c in n if isinstance(c, list) and c and c[0] == name]


def kid(n, name):
    k = kids(n, name)
    return k[0] if k else None


def underside(pcb_path, model_path):
    pcb = parse(open(pcb_path).read())
    feats = []   # (x, y, keepout radius, label)
    holes = []
    for fp in kids(pcb, 'footprint'):
        at = kid(fp, 'at'); X, Y = float(at[1]), float(at[2])
        name = fp[1][1] if isinstance(fp[1], tuple) else fp[1]
        for pd in kids(fp, 'pad'):
            pa = kid(pd, 'at'); sz = kid(pd, 'size'); dr = kid(pd, 'drill')
            x, y = X + float(pa[1]), Y + float(pa[2])
            r = max(float(sz[1]), float(sz[2])) / 2
            if pd[2] == 'np_thru_hole':
                if 'MountingHole' in name:
                    holes.append((x, y, float(dr[1])))
                else:
                    feats.append((x, y, r, 'switch post'))
            else:
                feats.append((x, y, r + 0.5, 'solder joint'))   # fillet and clipped lead
    for v in kids(pcb, 'via'):
        at = kid(v, 'at'); feats.append((float(at[1]), float(at[2]), float(kid(v, 'size')[1]) / 2, 'via'))
    keys = json.load(open(model_path))['keys']
    diodes = [((k['x'] + 8.9, k['y'] - 1.89), (k['x'] + 8.9, k['y'] + 5.73)) for k in keys]
    return feats, diodes, holes


def seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def keepout_margin(p, r, feats, diodes, diode_r=1.2):
    """Smallest edge-to-edge gap between a circle (p, r) and the underside features."""
    m = min(math.hypot(p[0] - x, p[1] - y) - fr - r for x, y, fr, _ in feats)
    m = min(m, min(seg_dist(p, a, b) - diode_r - r for a, b in diodes))
    return m


# ----------------------------------------------------------------------------
# Geometry helpers
# ----------------------------------------------------------------------------
def rrect(w, h, r, n_arc, m_x, m_y):
    """CCW rounded rectangle centred on the origin with fixed subdivision counts,
    so outlines of different sizes but the same corner centres line up index by index."""
    hw, hh = w / 2, h / 2
    cx, cy = hw - r, hh - r
    pts = []
    for i in range(m_y):
        pts.append((hw, -cy + 2 * cy * i / m_y))
    for i in range(n_arc):
        a = math.pi / 2 * i / n_arc
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    for i in range(m_x):
        pts.append((cx - 2 * cx * i / m_x, hh))
    for i in range(n_arc):
        a = math.pi / 2 + math.pi / 2 * i / n_arc
        pts.append((-cx + r * math.cos(a), cy + r * math.sin(a)))
    for i in range(m_y):
        pts.append((-hw, cy - 2 * cy * i / m_y))
    for i in range(n_arc):
        a = math.pi + math.pi / 2 * i / n_arc
        pts.append((-cx + r * math.cos(a), -cy + r * math.sin(a)))
    for i in range(m_x):
        pts.append((-cx + 2 * cx * i / m_x, -hh))
    for i in range(n_arc):
        a = 1.5 * math.pi + math.pi / 2 * i / n_arc
        pts.append((cx + r * math.cos(a), -cy + r * math.sin(a)))
    return pts


def circle(c, r, n):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def inside_rrect(p, w, h, r):
    hw, hh = w / 2, h / 2
    qx, qy = abs(p[0]), abs(p[1])
    if qx > hw or qy > hh:
        return False
    if qx > hw - r and qy > hh - r:
        return math.hypot(qx - (hw - r), qy - (hh - r)) <= r
    return True


def rrect_dist_inside(p, w, h, r):
    """Distance from an inside point to the rounded rectangle boundary."""
    hw, hh = w / 2, h / 2
    qx, qy = abs(p[0]), abs(p[1])
    if qx > hw - r and qy > hh - r:
        return r - math.hypot(qx - (hw - r), qy - (hh - r))
    return min(hw - qx, hh - qy)


# ----------------------------------------------------------------------------
# Mesh
# ----------------------------------------------------------------------------
class Mesh:
    def __init__(self):
        self.index, self.verts, self.tris = {}, [], []

    def vid(self, p):
        key = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
        if key not in self.index:
            self.index[key] = len(self.verts); self.verts.append(key)
        return self.index[key]

    def tri(self, a, b, c):
        ia, ib, ic = self.vid(a), self.vid(b), self.vid(c)
        if len({ia, ib, ic}) == 3:
            self.tris.append((ia, ib, ic))

    def band(self, loop, zt, zb, outward=True):
        n = len(loop)
        for i in range(n):
            j = (i + 1) % n
            a0, a1 = loop[i] + (zt,), loop[j] + (zt,)
            b0, b1 = loop[i] + (zb,), loop[j] + (zb,)
            if outward:
                self.tri(b0, b1, a1); self.tri(b0, a1, a0)
            else:
                self.tri(b0, a1, b1); self.tri(b0, a0, a1)

    def strip(self, outer, inner, z, up=True):
        n = len(outer)
        assert n == len(inner)
        for i in range(n):
            j = (i + 1) % n
            o0, o1, i0, i1 = outer[i] + (z,), outer[j] + (z,), inner[i] + (z,), inner[j] + (z,)
            if up:
                self.tri(o0, o1, i1); self.tri(o0, i1, i0)
            else:
                self.tri(o0, i1, o1); self.tri(o0, i0, i1)

    def fan(self, loop, z, up=True):
        """Convex loop only. Fans from the centroid so collinear runs give no slivers."""
        cx = sum(q[0] for q in loop) / len(loop); cy = sum(q[1] for q in loop) / len(loop)
        o = (cx, cy, z)
        for i in range(len(loop)):
            b, c = loop[i] + (z,), loop[(i + 1) % len(loop)] + (z,)
            if up:
                self.tri(o, b, c)
            else:
                self.tri(o, c, b)

    def check(self):
        edges = {}
        for t in self.tris:
            for k in range(3):
                e = (t[k], t[(k + 1) % 3]); edges[e] = edges.get(e, 0) + 1
        bad = sum(1 for (a, b), c in edges.items() if c != 1 or edges.get((b, a), 0) != 1)
        V = np.array(self.verts); T = np.array(self.tris)
        tri = V[T]
        vol = float(np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0)
        area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
        return dict(vertices=len(V), triangles=len(T), bad_edges=bad, degenerate=int((area < 1e-9).sum()),
                    euler=len(V) - len(edges) // 2 + len(T), volume_mm3=round(vol, 1),
                    size=[round(float(v), 3) for v in V.max(0) - V.min(0)], min_z=float(V[:, 2].min()))

    def write_stl(self, path, title):
        with open(path, 'wb') as f:
            f.write(title.encode()[:80].ljust(80, b' '))
            f.write(struct.pack('<I', len(self.tris)))
            for t in self.tris:
                a, b, c = (self.verts[i] for i in t)
                u = np.subtract(b, a); v = np.subtract(c, a); nrm = np.cross(u, v)
                nrm = nrm / (np.linalg.norm(nrm) or 1.0)
                f.write(struct.pack('<12fH', *nrm, *a, *b, *c, 0))


def floor_face(mesh, cav, cw, ch, cr, holes, z, ghost):
    """Up-facing floor: cavity outline minus circles, conforming Delaunay triangulation."""
    pts = list(cav)
    for loop, _, _ in holes:
        pts += loop
    keep_off = 1.0
    xs = np.arange(-cw / 2 + keep_off, cw / 2 - keep_off + 1e-9, 2.5)
    ys = np.arange(-ch / 2 + keep_off, ch / 2 - keep_off + 1e-9, 2.5)
    for x in xs:
        for y in ys:
            p = (float(x), float(y))
            if rrect_dist_inside(p, cw, ch, cr) < keep_off if inside_rrect(p, cw, ch, cr) else True:
                continue
            if any(math.hypot(p[0] - c[0], p[1] - c[1]) < r + keep_off for _, c, r in holes):
                continue
            pts.append(p)
    n_real = len(pts)
    allp = np.array(pts + list(ghost))
    tri = Delaunay(allp)
    kept = []
    for s in tri.simplices:
        if max(s) >= n_real:
            continue
        a, b, c = allp[s]
        g = ((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3)
        if not inside_rrect(g, cw, ch, cr):
            continue
        if any(math.hypot(g[0] - cc[0], g[1] - cc[1]) < r for _, cc, r in holes):
            continue
        if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
            s = (s[0], s[2], s[1])
        kept.append(tuple(int(i) for i in s))
    # every boundary edge of the region must be an edge of the triangulation
    used = {}
    for t in kept:
        for k in range(3):
            e = (t[k], t[(k + 1) % 3]); used[e] = used.get(e, 0) + 1
    boundary = {e for e in used if (e[1], e[0]) not in used}
    expect = set()
    off = 0
    loops = [cav] + [h[0] for h in holes]
    for li, loop in enumerate(loops):
        n = len(loop)
        for i in range(n):
            a, b = off + i, off + (i + 1) % n
            expect.add((a, b) if li == 0 else (b, a))   # holes run the other way round the region
        off += n
    assert boundary == expect, f'floor triangulation not conforming: {len(boundary ^ expect)} edges differ'
    for t in kept:
        mesh.tri(*(tuple(map(float, allp[i])) + (z,) for i in t))
    return len(kept)


# ----------------------------------------------------------------------------
# Build
# ----------------------------------------------------------------------------
def build(p, pcb_path, model_path):
    x1, y1, x2, y2 = p['board']
    bw, bh = x2 - x1, y2 - y1
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    to_stl = lambda q: (q[0] - cx, cy - q[1])          # KiCad (y down) to STL (y up)

    cw, ch, cr = bw + 2 * p['gap'], bh + 2 * p['gap'], p['board_r'] + p['gap']
    ow, oh, orr = cw + 2 * p['wall'], ch + 2 * p['wall'], cr + p['wall']
    m_x = math.ceil((ow - 2 * orr) / p['seg_max'])
    m_y = math.ceil((oh - 2 * orr) / p['seg_max'])
    outer = rrect(ow, oh, orr, p['arc_n'], m_x, m_y)
    cav = rrect(cw, ch, cr, p['arc_n'], m_x, m_y)
    ghost = rrect(cw + 2.0, ch + 2.0, cr + 1.0, p['arc_n'], m_x // 2, m_y // 2)

    z_floor = p['floor']
    z_seat = z_floor + p['stand']
    z_top = z_seat + p['pcb_t']

    feats, diodes, holes_k = underside(pcb_path, model_path)
    report = dict(outside=[round(ow, 3), round(oh, 3)], height=round(z_top, 3),
                  fits_A5=ow <= A5[0] and oh <= A5[1])

    # bosses under every mounting hole
    bosses = []
    for (hx, hy, hd) in holes_k:
        c = to_stl((hx, hy))
        bosses.append(dict(pcb=(hx, hy), c=c,
                           wall_gap=round(rrect_dist_inside(c, cw, ch, cr) - p['boss_d'] / 2, 3),
                           underside_gap=round(keepout_margin((hx, hy), p['boss_d'] / 2, feats, diodes), 3)))
    # support posts: keep targets that clear the underside
    posts, rejected = [], []
    for t in POST_TARGETS:
        m = keepout_margin(t, p['post_d'] / 2, feats, diodes)
        c = to_stl(t)
        wall = rrect_dist_inside(c, cw, ch, cr) - p['post_d'] / 2
        near = min([math.hypot(c[0] - b['c'][0], c[1] - b['c'][1]) - p['boss_d'] / 2 - p['post_d'] / 2 for b in bosses])
        if m >= p['clear'] and wall >= 0.8 - 1e-9 and near >= 1.0:
            posts.append(dict(pcb=t, c=c, underside_gap=round(m, 3)))
        else:
            rejected.append((t, round(m, 3)))
    report['bosses'] = bosses
    report['posts'] = len(posts)
    report['posts_rejected'] = rejected
    report['min_post_gap_to_underside_parts'] = round(min(q['underside_gap'] for q in posts), 3)

    mesh = Mesh()
    # outside, bottom and wall top
    mesh.fan(outer, 0.0, up=False)
    mesh.band(outer, z_top, 0.0, outward=True)
    mesh.strip(outer, cav, z_top, up=True)
    mesh.band(cav, z_top, z_floor, outward=False)
    # floor with circular openings for bosses and posts
    holes = []
    for b in bosses:
        loop = circle(b['c'], p['boss_d'] / 2, p['circle_n']); b['loop'] = loop
        holes.append((loop, b['c'], p['boss_d'] / 2))
    for q in posts:
        loop = circle(q['c'], p['post_d'] / 2, p['circle_n']); q['loop'] = loop
        holes.append((loop, q['c'], p['post_d'] / 2))
    report['floor_triangles'] = floor_face(mesh, cav, cw, ch, cr, holes, z_floor, ghost)
    # bosses with blind pilot holes
    for b in bosses:
        pil = circle(b['c'], p['pilot_d'] / 2, p['circle_n'])
        mesh.band(b['loop'], z_seat, z_floor, outward=True)
        mesh.strip(b['loop'], pil, z_seat, up=True)
        mesh.band(pil, z_seat, p['pilot_floor'], outward=False)
        mesh.fan(pil, p['pilot_floor'], up=True)
    # posts
    for q in posts:
        mesh.band(q['loop'], z_seat, z_floor, outward=True)
        mesh.fan(q['loop'], z_seat, up=True)
    report['mesh'] = mesh.check()
    report['screw'] = dict(engagement=round(z_seat - p['pilot_floor'], 2), suggested='M2 x 6 pan head, 6 pcs')
    return mesh, report, dict(bosses=bosses, posts=posts, feats=feats, diodes=diodes,
                              outline=dict(outer=outer, cav=cav), to_stl=(cx, cy),
                              z=dict(floor=z_floor, seat=z_seat, top=z_top))


if __name__ == '__main__':
    pcb_path, model_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
    mesh, rep, _ = build(P, pcb_path, model_path)
    mesh.write_stl(out + '/C_keyboard_tray.stl', 'C keyboard minimum tray, rev 3 PCB')
    printable = {k: v for k, v in rep.items() if k != 'bosses'}
    printable['bosses'] = [{k: v for k, v in b.items() if k in ('pcb', 'wall_gap', 'underside_gap')} for b in rep['bosses']]
    print(json.dumps(printable, indent=1, default=str))
