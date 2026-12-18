"""Shared geometry for cases that plug into LEGO-compatible bricks.

A case is a tray and a lid. Outside it is a brick: a whole number of studs long and
wide, a whole number of plates tall, studs on the lid and sockets under the tray, so it
stacks on a baseplate, on bricks and on another case.

Frame: x along the length, y along the width, z up. The origin is the outside bottom
corner of the tray. Units are millimetres.

Both parts print without supports as they are modelled: the tray with its sockets on the
bed, the lid with its plug on the bed and its studs up.
"""
from __future__ import annotations

import math

import cadquery as cq

PITCH = 8.0   # stud to stud
PLATE = 3.2   # one plate; a brick is three
PLAY = 0.1    # taken off each side, so neighbours on a baseplate do not rub

#: What decides how hard two parts grip. Printed plastic differs from moulded: print the
#: coupon first and change these, not the cases.
FIT = dict(
    stud_d=4.8,        # stud diameter
    stud_h=1.7,        # stud height
    stud_chamfer=0.2,  # eases a stud into a socket
    socket_depth=1.9,  # the hollow under the tray; a stud is 1.7 tall
    skirt=1.45,        # wall of that hollow; 1.5 would touch the outer studs exactly
    tube_od=6.5,       # the tubes between four studs
    tube_id=4.8,
)


def box(x0, x1, y0, y1, z0, z1):
    """A block between two corners."""
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def rod_y(x, z, radius, y0, y1):
    """A cylinder along y."""
    return cq.Workplane("XY").add(
        cq.Solid.makeCylinder(radius, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)))


def _frustum(x0, x1, y0, y1, z0, grow, height):
    """A rectangle at z0 that widens by `grow` on every side over `height`."""
    solid = (cq.Workplane("XY").rect(x1 - x0, y1 - y0)
             .workplane(offset=height).rect(x1 - x0 + 2 * grow, y1 - y0 + 2 * grow)
             .loft(combine=True))
    return solid.translate(((x0 + x1) / 2, (y0 + y1) / 2, z0))


def _ridge_x(x0, x1, y, z, side):
    """A square bar along x, turned on its edge and centred on (y, z).

    Half of it stands out of a face at y as a 45-degree ridge, which prints without
    support and lets a lid cam past it both ways.
    """
    return (cq.Workplane("XY").box(x1 - x0, side, side)
            .rotate((0, 0, 0), (1, 0, 0), 45).translate(((x0 + x1) / 2, y, z)))


def stud_points(nx, ny):
    return [(PITCH * (i + 0.5) - PLAY, PITCH * (j + 0.5) - PLAY)
            for i in range(nx) for j in range(ny)]


def tube_points(nx, ny):
    return [(PITCH * i - PLAY, PITCH * j - PLAY)
            for i in range(1, nx) for j in range(1, ny)]


def studs(nx, ny, z, fit=FIT):
    """Every stud of an nx by ny top, standing on z."""
    one = (cq.Workplane("XY").circle(fit["stud_d"] / 2).extrude(fit["stud_h"])
           .faces(">Z").edges().chamfer(fit["stud_chamfer"])).val()
    return cq.Compound.makeCompound(
        [one.translate(cq.Vector(x, y, z)) for x, y in stud_points(nx, ny)])


def sockets(solid, nx, ny, fit=FIT):
    """Hollow the underside of `solid` so it presses onto studs."""
    length, width = nx * PITCH - 2 * PLAY, ny * PITCH - 2 * PLAY
    skirt, depth = fit["skirt"], fit["socket_depth"]
    solid = solid.cut(box(skirt, length - skirt, skirt, width - skirt, -1, depth))
    points = tube_points(nx, ny)
    if points:
        solid = solid.union(cq.Workplane("XY").pushPoints(points)
                            .circle(fit["tube_od"] / 2).circle(fit["tube_id"] / 2)
                            .extrude(depth))
    return solid


def brick(nx, ny, plates, fit=FIT):
    """A plain brick: what the coupon is, to try the fit before a case is printed."""
    length, width = nx * PITCH - 2 * PLAY, ny * PITCH - 2 * PLAY
    height = plates * PLATE
    solid = sockets(box(0, length, 0, width, 0, height), nx, ny, fit)
    return solid.union(studs(nx, ny, height, fit))


class Case:
    """The tray and the lid of one case, before anything is cut for a board.

    The lid is a slab: a plug that drops inside the walls, and a flange that covers
    them, so every stud stands on the lid. The plug's sides lean out at 45 degrees into a
    matching seat on the walls, which centres the lid and is what lets the flange print
    without support. A ridge along each long side of the plug snaps into a groove in the
    wall.
    """

    def __init__(self, nx, ny, plates, *, wall=2.0, plug=3.0, plug_straight=1.6,
                 flange=1.5, clear=0.15, snap=0.40, ridges=(), fit=FIT):
        self.nx, self.ny, self.plates, self.fit = nx, ny, plates, fit
        self.L = nx * PITCH - 2 * PLAY
        self.W = ny * PITCH - 2 * PLAY
        self.H = plates * PLATE
        self.wall = wall
        self.floor = PLATE                 # top of the floor: the tray's foot is one plate
        self.lid_z = self.H - plug - flange  # underside of the lid: the ceiling inside
        self.rim_z = self.H - flange       # top of the walls
        self.plug_straight = plug_straight
        self.lean = plug - plug_straight   # how far the plug's sides lean out
        self.clear = clear                 # plug to wall, each side
        self.snap = snap                   # how far a ridge stands out of the plug
        self.ridges = tuple(ridges)        # (x0, x1) stretches that carry a ridge
        self.ridge_z = self.lid_z + plug_straight / 2

    def tray(self):
        L, W, w = self.L, self.W, self.wall
        solid = box(0, L, 0, W, 0, self.rim_z)
        solid = solid.cut(box(w, L - w, w, W - w, self.floor, self.rim_z + 1))
        solid = solid.cut(_frustum(w, L - w, w, W - w, self.lid_z + self.plug_straight,
                                   self.lean + 0.01, self.lean + 0.01))
        solid = sockets(solid, self.nx, self.ny, self.fit)
        # A groove a little deeper and taller than the ridge it holds.
        side = (self.snap - self.clear + 0.2) * math.sqrt(2)
        for x0, x1 in self.ridges:
            for y in (w, W - w):
                solid = solid.cut(_ridge_x(x0 - 0.5, x1 + 0.5, y, self.ridge_z, side))
        return solid

    def lid(self):
        L, W, w, c = self.L, self.W, self.wall, self.clear
        solid = box(0, L, 0, W, self.rim_z, self.H)
        solid = solid.union(box(w + c, L - w - c, w + c, W - w - c, self.lid_z, self.rim_z))
        solid = solid.union(_frustum(w + c, L - w - c, w + c, W - w - c,
                                     self.lid_z + self.plug_straight, self.lean, self.lean))
        side = self.snap * math.sqrt(2)
        for x0, x1 in self.ridges:
            for y in (w + c, W - w - c):
                solid = solid.union(_ridge_x(x0, x1, y, self.ridge_z, side))
        return solid.union(studs(self.nx, self.ny, self.H, self.fit))

    def lid_as_printed(self, lid):
        """The lid moved down so its plug is on the bed."""
        return lid.translate((0, 0, -self.lid_z))

    def pry_notch(self, tray, width=12.0):
        """A slot under the lid's edge at the x = 0 end, for a fingernail or a blade."""
        return tray.cut(box(-1, 1.2, self.W / 2 - width / 2, self.W / 2 + width / 2,
                            self.rim_z - 0.8, self.rim_z + 1))
