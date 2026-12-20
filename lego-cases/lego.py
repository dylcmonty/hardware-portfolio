"""Shared geometry for chassis that plug into LEGO-compatible bricks.

A chassis is a tray and a lid. Outside it is a brick: a whole number of studs long and
wide, a whole number of plates tall, studs on the lid and sockets under the tray, so it
stacks on a baseplate, on bricks and on another case.

Frame: x along the length, y along the width, z up. The origin is the outside bottom
corner of the tray. Units are millimetres.

Both parts print without supports as they are modelled: the tray with its sockets on the
bed, the lid with its plug on the bed and its studs up.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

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
                 flange=1.5, clear=0.15, snap=0.40, ridges=(), ridges_far=None, fit=FIT):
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
        self.ridges = tuple(ridges)        # (x0, x1) stretches that carry a ridge, at y = wall
        # The far long wall has the same ridges unless it is given its own: a wall that
        # is notched for cables cannot carry a ridge across the notch.
        self.ridges_far = self.ridges if ridges_far is None else tuple(ridges_far)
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
        for y, ridges in ((w, self.ridges), (W - w, self.ridges_far)):
            for x0, x1 in ridges:
                solid = solid.cut(_ridge_x(x0 - 0.5, x1 + 0.5, y, self.ridge_z, side))
        return solid

    def lid(self):
        L, W, w, c = self.L, self.W, self.wall, self.clear
        solid = box(0, L, 0, W, self.rim_z, self.H)
        solid = solid.union(box(w + c, L - w - c, w + c, W - w - c, self.lid_z, self.rim_z))
        solid = solid.union(_frustum(w + c, L - w - c, w + c, W - w - c,
                                     self.lid_z + self.plug_straight, self.lean, self.lean))
        side = self.snap * math.sqrt(2)
        for y, ridges in ((w + c, self.ridges), (W - w - c, self.ridges_far)):
            for x0, x1 in ridges:
                solid = solid.union(_ridge_x(x0, x1, y, self.ridge_z, side))
        return solid.union(studs(self.nx, self.ny, self.H, self.fit))

    def lid_as_printed(self, lid):
        """The lid moved down so its plug is on the bed."""
        return lid.translate((0, 0, -self.lid_z))

    def pry_notch(self, tray, width=12.0):
        """A slot under the lid's edge at the x = 0 end, for a fingernail or a blade."""
        return tray.cut(box(-1, 1.2, self.W / 2 - width / 2, self.W / 2 + width / 2,
                            self.rim_z - 0.8, self.rim_z + 1))


# --------------------------------------------------------------------------------------
# A case of any outline made of whole studs: a T, an L, a step
# --------------------------------------------------------------------------------------
def _ridge_y(y0, y1, x, z, side):
    """`_ridge_x`, turned to run along y and centred on (x, z)."""
    return (cq.Workplane("XY").box(side, y1 - y0, side)
            .rotate((0, 0, 0), (0, 1, 0), 45).translate((x, (y0 + y1) / 2, z)))


class ShapedCase(Case):
    """A case like `Case`, on an outline made of whole studs instead of a rectangle.

    `cells` are rectangles of studs, (i0, i1, j0, j1): studs i0 to i1 - 1 along x and j0
    to j1 - 1 along y, counted from the outline's lower-left corner. Their union is the
    outline; it must be one piece. Walls, the lid's seat, its snap ridges, the sockets
    underneath and the studs on top follow the outline as `Case` does for a rectangle,
    and the frame is the same: x = 0 and y = 0 are the outside of the walls at stud 0.

    `ridges` are where the lid snaps in, each (axis, a0, a1, face, outward): a ridge along
    `axis` ("x" or "y") from a0 to a1, on the wall whose inside face is at `face`, and
    whose outside is toward `outward` (-1 or +1) along the other axis.
    """

    def __init__(self, cells, plates, *, ridges=(), **kw):
        self.cells = [tuple(c) for c in cells]
        nx = max(c[1] for c in self.cells) - min(c[0] for c in self.cells)
        ny = max(c[3] for c in self.cells) - min(c[2] for c in self.cells)
        super().__init__(nx, ny, plates, **kw)
        self.ridges = ()
        self.ridges_far = ()
        self.shaped_ridges = tuple(ridges)
        blocks = None
        for i0, i1, j0, j1 in self.cells:
            block = box(i0 * PITCH, i1 * PITCH, j0 * PITCH, j1 * PITCH, 0, 1)
            blocks = block if blocks is None else blocks.union(block)
        faces = blocks.faces("<Z").vals()
        if len(faces) != 1:
            raise ValueError("the cells of a ShapedCase must make one piece")
        self._grid = faces[0].outerWire()

    def inside(self, i, j) -> bool:
        """Whether stud (i, j) is part of the outline."""
        return any(i0 <= i < i1 and j0 <= j < j1 for i0, i1, j0, j1 in self.cells)

    def _ring(self, inset):
        """The outline moved in by `inset` from its outside, in the case's frame."""
        wires = self._grid.offset2D(-(PLAY + inset), "intersection")
        if len(wires) != 1:
            raise ValueError(f"the outline does not survive an inset of {inset} mm")
        return wires[0].translate(cq.Vector(-PLAY, -PLAY, 0))

    def prism(self, inset, z0, z1):
        """The outline moved in by `inset`, from z0 to z1."""
        wire = self._ring(inset).translate(cq.Vector(0, 0, z0))
        return cq.Workplane("XY").add(cq.Solid.extrudeLinear(wire, [], cq.Vector(0, 0, z1 - z0)))

    def flare(self, inset, z0, grow, height):
        """The outline moved in by `inset` at z0, widening by `grow` over `height`."""
        low = self._ring(inset).translate(cq.Vector(0, 0, z0))
        high = self._ring(inset - grow).translate(cq.Vector(0, 0, z0 + height))
        return cq.Workplane("XY").add(cq.Solid.makeLoft([low, high], ruled=True))

    def stud_points(self):
        return [(PITCH * (i + 0.5) - PLAY, PITCH * (j + 0.5) - PLAY)
                for i in range(self.nx) for j in range(self.ny) if self.inside(i, j)]

    def tube_points(self):
        return [(PITCH * i - PLAY, PITCH * j - PLAY)
                for i in range(1, self.nx) for j in range(1, self.ny)
                if all(self.inside(i + di, j + dj) for di in (-1, 0) for dj in (-1, 0))]

    def _sockets(self, solid):
        fit = self.fit
        solid = solid.cut(self.prism(fit["skirt"], -1, fit["socket_depth"]))
        points = self.tube_points()
        if points:
            solid = solid.union(cq.Workplane("XY").pushPoints(points)
                                .circle(fit["tube_od"] / 2).circle(fit["tube_id"] / 2)
                                .extrude(fit["socket_depth"]))
        return solid

    def _ridge(self, axis, a0, a1, across, side):
        if axis == "x":
            return _ridge_x(a0, a1, across, self.ridge_z, side)
        return _ridge_y(a0, a1, across, self.ridge_z, side)

    def tray(self):
        w = self.wall
        solid = self.prism(0, 0, self.rim_z)
        solid = solid.cut(self.prism(w, self.floor, self.rim_z + 1))
        solid = solid.cut(self.flare(w, self.lid_z + self.plug_straight, self.lean + 0.01, self.lean + 0.01))
        solid = self._sockets(solid)
        side = (self.snap - self.clear + 0.2) * math.sqrt(2)
        for axis, a0, a1, face, _ in self.shaped_ridges:
            solid = solid.cut(self._ridge(axis, a0 - 0.5, a1 + 0.5, face, side))
        return solid

    def lid(self):
        w, c = self.wall, self.clear
        solid = self.prism(0, self.rim_z, self.H)
        solid = solid.union(self.prism(w + c, self.lid_z, self.rim_z))
        solid = solid.union(self.flare(w + c, self.lid_z + self.plug_straight, self.lean, self.lean))
        side = self.snap * math.sqrt(2)
        for axis, a0, a1, face, outward in self.shaped_ridges:
            solid = solid.union(self._ridge(axis, a0, a1, face + outward * c * -1, side))
        one = (cq.Workplane("XY").circle(self.fit["stud_d"] / 2).extrude(self.fit["stud_h"])
               .faces(">Z").edges().chamfer(self.fit["stud_chamfer"])).val()
        return solid.union(cq.Workplane("XY").add(cq.Compound.makeCompound(
            [one.translate(cq.Vector(x, y, self.H)) for x, y in self.stud_points()])))


# --------------------------------------------------------------------------------------
# A spring bar: what keeps a board with no mounting holes down on its supports
# --------------------------------------------------------------------------------------
class Bar:
    """A flat bar pushed through a slot in one long wall, across the top of a connector,
    into a slot in the other wall.

    The slots are set so that the bar's underside is `press` lower than the top of the
    connector it crosses. The connector bows the bar upward by that much, and the bar
    presses the connector, and the board it is soldered to, down. How thick the board is
    and how tall the connector is need not be known closer than the bar can bow: it
    holds from no press at all to about a millimetre.

    It prints lying on its side, so the bending is along the layers and not across them.

        x          where its middle crosses the case
        part_top   z of the top of the connector, as drawn
        thick      the bar's thickness, top to bottom
    """

    WIDTH = 3.0       # along x
    PRESS = 0.5       # how far the connector bows the bar, as drawn
    SLACK = 0.6       # slot height over the bar's thickness: room for the detent, and for a bridge that sags
    DETENT = 0.25     # a bump on top, just inside each wall, that keeps the bar from creeping out
    RAMP = (0.5, 2.5) # each end's underside rises by this much over this length, to climb the connector

    def __init__(self, case: "Case", x: float, part_top: float, thick: float):
        self.case, self.x, self.thick = case, x, thick
        self.ceiling = part_top - self.PRESS + thick     # top of the slots
        self.floor = self.ceiling - thick - self.SLACK   # bottom of the slots

    def slots(self, tray):
        """Cut the two slots. Their mouths inside the case are a little taller, to lead
        the bar's end in."""
        c, half = self.case, self.WIDTH / 2 + 0.2
        for y0, y1, inner0, inner1 in ((-1, c.wall + 0.01, c.wall - 0.6, c.wall + 0.01),
                                       (c.W - c.wall - 0.01, c.W + 1, c.W - c.wall - 0.01, c.W - c.wall + 0.6)):
            tray = tray.cut(box(self.x - half, self.x + half, y0, y1, self.floor, self.ceiling))
            tray = tray.cut(box(self.x - half, self.x + half, inner0, inner1,
                                self.floor - 0.4, self.ceiling + 0.4))
        return tray

    def _profile(self):
        """The bar seen along x: (y, z) with z = 0 at its top."""
        W, t, w = self.case.W, self.thick, self.case.wall
        rise, run = self.RAMP
        d = self.DETENT
        top = [(0, 0)]
        for y in (w + 0.25, W - w - 0.25 - 1.6):          # a detent just inside each wall
            top += [(y, 0), (y + 0.4, d), (y + 1.2, d), (y + 1.6, 0)]
        top += [(W, 0)]
        return top + [(W, -t + rise), (W - run, -t), (run, -t), (0, -t + rise)]

    def printed(self):
        """The bar as it prints: on its side, the profile on the bed."""
        return cq.Workplane("XY").polyline(self._profile()).close().extrude(self.WIDTH)

    def placed(self):
        """The bar where it sits in the case, pressed up against the tops of its slots."""
        solid = cq.Workplane("YZ").polyline(self._profile()).close().extrude(self.WIDTH)
        return solid.translate((self.x - self.WIDTH / 2, 0, self.ceiling))


# --------------------------------------------------------------------------------------
# What a chassis file hands back
# --------------------------------------------------------------------------------------
ROOM = "room:"


@dataclass
class Design:
    name: str
    title: str
    case: Case
    tray: cq.Workplane
    lid: cq.Workplane
    board: list = field(default_factory=list)    # (name, solid, colour): a stand-in for the board,
                                                 # or, named ROOM..., room kept clear for a plug or
                                                 # a lead: checked like a part, and not drawn
    notes: list = field(default_factory=list)
    bars: list = field(default_factory=list)     # Bar: spring bars that hold the board down
    spare_bars: int = 1                          # printed beside the ones the chassis needs


GREEN, STEEL, BLACK, YELLOW, WHITE = ((0.05, 0.42, 0.2), (0.75, 0.76, 0.78), (0.12, 0.12, 0.13),
                                      (0.9, 0.75, 0.1), (0.92, 0.92, 0.9))


def vents(tray, case, xs, z0, z1, *, near=False, far=False, width=2.0):
    """Upright slots through the long walls. A 2 mm top bridges without support."""
    for x in xs:
        if near:
            tray = tray.cut(box(x, x + width, -1, case.wall + 0.01, z0, z1))
        if far:
            tray = tray.cut(box(x, x + width, case.W - case.wall - 0.01, case.W + 1, z0, z1))
    return tray
