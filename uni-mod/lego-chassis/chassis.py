"""The chassis of the Uni-mod: a gigabit switch board, a W5500 board and two ix jacks.

`design()` returns the tray, the lid, and stand-ins for the parts, which are used to
check nothing collides and to show the parts in the assembly view.

A box of 9 by 11 studs, in two storeys at the front. Seen from above, x across, y from
the front wall (y = 0) to the back:

    low, at the front:     ix A clicked into the left wall and ix B into the right, back to
                           back, their hoods almost on the floor
    above them:            the switch on tall posts, its board clear of the hoods
    behind, crosswise:     the W5500 board low on the floor, its RJ45 jack's mouth toward
                           the left wall, with room there for a plug on a short lead

    ix A  ->  switch, port RJ4 (its left edge)
    ix B  ->  switch, port RJ2 (its right edge)
    switch, port RJ5 (its back edge)   ->  the W5500 board's jack, by a plug on a short lead
    switch, port RJ3 (its front edge)  ->  spare: its lead leaves through the front wall

Where each number comes from:

- HARTING ix Industrial 10A-1 jack SL-S, 09 45 181 2569 XL: the panel cutout for a
  2.0 mm wall from HARTING's drawing (`../sources/09451812569XL_TS.pdf`, page 2), and the
  jack's shape from HARTING's STEP model (`../sources/09451812569XL_STP.stp`), which is
  also the stand-in. The jack is held as HARTING draws it: its plastic hood's face against
  the inside of the wall, its metal latches sprung out in front of the wall.
- Adafruit W5500 breakout (6348): Adafruit's own board file
  (`../sources/Adafruit-Wiz5500-...-main.zip`): 26.67 x 42.04 mm, four 2.5 mm holes, the
  RJ45 MagJack's outline. The jack's height is not in the file: 13.6 mm is assumed.
- LX-SG401 switch board: 38 x 38 mm from the seller's page. **The holes and the ports were
  measured on a product photo**, scaled to that 38 mm, on 2026-12-19: about 2.2 mm holes,
  34.2 by 34.7 mm apart. How tall its parts are is assumed (see `SWITCH_*`). Its headers
  stand a little past the board's edge in the photo, which is how a header whose plug goes
  in from the side sits: the room left for each plug is beside the board, and 3.4 mm over
  it. That too is from the photo, not the board.

Frames: the switch board's x right and y up as in the photo, from its lower-left corner;
the W5500 board's as in Adafruit's file, from its corner by the pin header.
"""
from __future__ import annotations

from pathlib import Path

import cadquery as cq

from lego import BLACK, ROOM, STEEL, WHITE, Design, ShapedCase, box

SOURCES = Path(__file__).resolve().parent.parent / "sources"

# ---------------------------------------------------------------- LX-SG401 (photo)
SWITCH = 38.0
SWITCH_THICK = 1.6                 # assumed
SWITCH_UNDER = 4.5                 # the four transformers underneath: assumed, from the photo
SWITCH_PLUG_TALL = 4.0             # 1.25 mm headers on top: assumed
SWITCH_HOLES = [(19.0 + dx, 19.0 + dy) for dx in (-17.1, 17.1) for dy in (-17.35, 17.35)]
#: name: (x0, x1, y0, y1), from the photo
SWITCH_PORTS = {
    "RJ5 (to the W5500)": (11.0, 27.0, 35.2, 39.5),
    "RJ3 (spare)":        (11.0, 26.7, -0.1, 5.0),
    "RJ4 (ix A)":         (-0.6, 4.7, 13.6, 27.6),
    "RJ2 (ix B)":         (33.5, 38.4, 7.6, 21.4),
    "power":              (33.6, 38.4, 25.2, 33.9),
}

# ---------------------------------------------------------------- Adafruit 6348 (board file)
ADA_L, ADA_W, ADA_THICK = 26.67, 42.04, 1.6
ADA_HOLES = [(2.54, 19.68), (24.13, 19.68), (2.54, 39.37), (24.13, 39.37)]   # 2.5 mm, plated
ADA_JACK = (5.21, 21.54, 23.36, 45.0)       # the MagJack's outline; its mouth is at y = 45.0
ADA_JACK_TALL = 13.6                        # assumed
ADA_HEADER = (3.05 - 1.27, 23.37 + 1.27, 2.54 - 1.27, 2.54 + 1.27)
ADA_HEADER_TALL = 8.5                       # a pin header, if one is fitted: assumed

# ---------------------------------------------------------------- HARTING 09 45 181 2569 XL
#: The panel cutout for a 2.0 mm panel: a 14.1 by 8.9 mm opening, and in the middle of each
#: long side an ear that takes it to 11.1 mm over 4.8 mm, for the latch's tail.
CUT_LONG, CUT_SHORT, EAR_TALL, EAR_WIDE = 14.1, 8.9, 11.1, 4.8
PRINT = 0.10                       # added on each side: a printed hole comes out small
HOOD_W, HOOD_H, HOOD_DEEP = 15.7, 11.0, 17.0   # the hood behind the wall (the model's own)
CABLE_STUB = 3.0                   # how much of the model's 6.4 mm cable is kept: where the wires leave
FACE = 0.05                        # where the model's hood face is, along its axis

# ---------------------------------------------------------------- the layout
JACK_Z = 9.6                       # height of the ix jacks' axis: the hood 0.75 mm off the floor
OVER_HOODS = 3.4                   # between the hoods' tops and the switch board, for the jacks' wires
FRONT_ROOM = 10.0                  # in front of the switch, for the spare port's plug
SIDE_PLUG = 9.5                    # from the switch's edge: a side-entry 1.25 mm plug and its wires' bend
SIDE_PLUG_TALL = 4.0               # that plug's height over the board: assumed
STAND_ADA = 4.0                    # posts under the W5500 board: room for its jack's pegs
RJ45_ROOM = 18.5                   # from the W5500 jack's mouth to the left wall: a plug, then its wires' bend
#: Which way the W5500 jack's mouth faces: -1 the left wall (ix A's side), +1 the right.
ADA_FACES = -1


def _harting():
    """The jack as HARTING models it, with 3 mm of its cable, its axis along the model's z
    with the mating face at z = 11 and the hood's face at z = 0. None if the model is not
    beside this file, as in a copy without the sources."""
    path = SOURCES / "09451812569XL_STP.stp"
    if not path.is_file():
        return None
    solid = max(cq.importers.importStep(str(path)).val().Solids(), key=lambda s: s.Volume())
    keep = HOOD_DEEP + CABLE_STUB
    return solid.intersect(cq.Solid.makeBox(40, 40, 11.5 + keep, cq.Vector(-20, -20, -keep)))


def _placed(solid, matrix, at):
    """`solid` turned by `matrix` (rows; a rotation) and moved to `at`."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.gp import gp_Trsf
    (a, b, c), (d, e, f), (g, h, i) = matrix
    turn = gp_Trsf()
    turn.SetValues(a, b, c, at[0], d, e, f, at[1], g, h, i, at[2])
    return cq.Workplane("XY").add(cq.Shape.cast(BRepBuilderAPI_Transform(solid.wrapped, turn, True).Shape()))


def _jack_cut(x_wall0: float, x_wall1: float, y: float, z: float):
    """HARTING's cutout through one end wall, its long side across the wall."""
    p = PRINT
    body = box(x_wall0, x_wall1, y - CUT_LONG / 2 - p, y + CUT_LONG / 2 + p,
               z - CUT_SHORT / 2 - p, z + CUT_SHORT / 2 + p)
    ears = box(x_wall0, x_wall1, y - EAR_WIDE / 2 - p, y + EAR_WIDE / 2 + p,
               z - EAR_TALL / 2 - p, z + EAR_TALL / 2 + p)
    return body.union(ears)


def _slots_y(tray, x0, x1, ys, z0, z1, width=2.0):
    """Upright vent slots through a wall that runs along y. A 2 mm top bridges."""
    for y in ys:
        tray = tray.cut(box(x0, x1, y, y + width, z0, z1))
    return tray


def design():
    """A box of 9 by 11 studs, 10 plates tall.

    Its width is the two jacks' hoods, with the switch's transformers between them; the
    W5500 board lies across it with room for a plug in front of its jack. Its length is the
    spare port's plug, the switch, the room for the plug in its back port, and the W5500
    board's width. Its height is the hoods, the wires over them, the switch and the plugs
    in its ports, which stand above the W5500's jack.
    """
    w = 2.0
    case = ShapedCase([(0, 9, 0, 11)], 10, wall=w, snap=0.40, ridges=(
        ("y", 8.0, 39.0, w, -1), ("y", 50.0, 84.0, w, -1),
        ("y", 8.0, 39.0, 9 * 8.0 - 0.2 - w, 1), ("y", 50.0, 57.0, 9 * 8.0 - 0.2 - w, 1),
        ("y", 79.0, 84.0, 9 * 8.0 - 0.2 - w, 1),
        ("x", 8.0, 28.0, w, -1), ("x", 44.0, 64.0, w, -1),
        ("x", 8.0, 28.0, 11 * 8.0 - 0.2 - w, 1), ("x", 44.0, 64.0, 11 * 8.0 - 0.2 - w, 1),
    ))
    L, W = case.L, case.W
    floor = case.floor
    mid = L / 2

    # The ix jacks, one in each side wall, back to back, under the middle of the switch.
    sx, sy = mid - SWITCH / 2, w + FRONT_ROOM
    jack_y = sy + SWITCH / 2
    hood_top = JACK_Z + HOOD_H / 2
    # The switch over them: its board clear of the hoods by OVER_HOODS. Its transformers
    # hang between the hoods' backs, not over them.
    s_under = hood_top + OVER_HOODS
    s_top = s_under + SWITCH_THICK
    stand_switch = s_under - floor
    plug_top = s_top + SIDE_PLUG_TALL
    assert plug_top + 3.0 <= case.lid_z, "no room over the switch's plugs"
    for x0, x1 in ((w + HOOD_DEEP + CABLE_STUB, sx + 5.0), (sx + SWITCH - 5.0, L - w - HOOD_DEEP - CABLE_STUB)):
        assert x0 <= x1 + 0.2, "the switch's transformers are over a hood"

    # The W5500 board across the box, behind the room for the plug in the switch's back
    # port, its jack's mouth RJ45_ROOM from the wall it faces.
    back_port = sy + SWITCH_PORTS["RJ5 (to the W5500)"][3]
    ada_y = back_port + SIDE_PLUG - ADA_JACK[0] + 0.5        # the jack starts behind that room
    if ADA_FACES < 0:
        mouth_x = w + RJ45_ROOM

        def ada(x, y):
            """A point of the W5500 board, from its own frame into the chassis."""
            return mouth_x + (ADA_JACK[3] - y), ada_y + x
    else:
        mouth_x = L - w - RJ45_ROOM

        def ada(x, y):
            return mouth_x - (ADA_JACK[3] - y), ada_y + ADA_L - x
    a_under = floor + STAND_ADA
    a_top = a_under + ADA_THICK
    assert ada_y + ADA_L + 1.0 <= W - w, "the W5500 board does not fit before the back wall"
    assert a_top + ADA_JACK_TALL + 3.0 <= case.lid_z, "no room over the W5500's jack"

    tray = case.tray()
    # A slot under the lid's edge in the back wall, for a fingernail or a blade.
    tray = tray.cut(box(30.0, 42.0, W - 1.2, W + 1, case.rim_z - 0.8, case.rim_z + 1))

    # Posts. Each pilot hole goes on through the floor, so a screw cannot bottom out.
    switch_holes = [(sx + x, sy + y) for x, y in SWITCH_HOLES]
    ada_holes = [ada(x, y) for x, y in ADA_HOLES]
    for holes, radius, pilot, height in ((switch_holes, 2.3, 0.80, stand_switch),   # M2
                                         (ada_holes, 2.6, 1.05, STAND_ADA)):        # M2.5
        tray = tray.union(cq.Workplane("XY").workplane(offset=floor - 0.01)
                          .pushPoints(holes).circle(radius).extrude(height + 0.01))
        tray = tray.cut(cq.Workplane("XY").workplane(offset=case.fit["socket_depth"] - 0.3)
                        .pushPoints(holes).circle(pilot).extrude(floor + height))

    # The two ix jacks, facing out of the side walls.
    tray = tray.cut(_jack_cut(-1, w + 0.01, jack_y, JACK_Z))
    tray = tray.cut(_jack_cut(L - w - 0.01, L + 1, jack_y, JACK_Z))
    # A pad under each hood, so a pulled cable cannot lever the jack in the wall.
    cradle_top = JACK_Z - HOOD_H / 2 - 0.15
    for x0, x1 in ((w - 0.01, w + FACE + 14.0), (L - w - FACE - 14.0, L - w + 0.01)):
        tray = tray.union(box(x0, x1, jack_y - 6.0, jack_y + 6.0, floor - 0.01, cradle_top))

    # Notches under the lid. Beside each jack, for the power cable that runs alongside the
    # ix cable: on the right it meets the switch's power port. In the front wall, for the
    # spare port's lead. In the side wall by the W5500's pin header, for its wires and
    # power in.
    notch_z = hood_top
    for x0, x1 in ((-1, w + 0.01), (L - w - 0.01, L + 1)):
        tray = tray.cut(box(x0, x1, jack_y + 10.5, jack_y + 16.5, notch_z, case.rim_z + 1))
    spare_x = sx + sum(SWITCH_PORTS["RJ3 (spare)"][:2]) / 2
    tray = tray.cut(box(spare_x - 5.0, spare_x + 5.0, -1, w + 0.01, s_under - 1.5, case.rim_z + 1))
    header_y = ada_y + ADA_L / 2
    header_wall = (L - w - 0.01, L + 1) if ADA_FACES < 0 else (-1, w + 0.01)
    tray = tray.cut(box(*header_wall, header_y - 8.0, header_y + 8.0, a_top + 3.0, case.rim_z + 1))

    # Air: the switch draws up to about 5 W. Slots in both side walls beside it, above
    # the hoods, and in the front wall either side of the spare port's notch.
    beside = [sy + 1.0 + 4.0 * k for k in range(7)]
    tray = _slots_y(tray, -1, w + 0.01, beside, hood_top + 1.5, case.lid_z - 2.5)
    tray = _slots_y(tray, L - w - 0.01, L + 1, beside, hood_top + 1.5, case.lid_z - 2.5)
    for x in [spare_x - 21.0 + 4.0 * k for k in range(4)] + [spare_x + 9.0 + 4.0 * k for k in range(4)]:
        tray = tray.cut(box(x, x + 2.0, -1, w + 0.01, hood_top + 1.5, case.lid_z - 2.5))

    # ------------------------------------------------------------ stand-ins
    board = []
    blank = box(sx, sx + SWITCH, sy, sy + SWITCH, s_under, s_top)
    blank = blank.cut(cq.Workplane("XY").workplane(offset=s_under - 1).pushPoints(switch_holes)
                      .circle(1.1).extrude(SWITCH_THICK + 2))
    board.append(("switch board", blank, BLACK))
    board.append(("switch transformers", box(sx + 5.0, sx + SWITCH - 5.0, sy + 5.0, sy + SWITCH - 5.0,
                                              s_under - SWITCH_UNDER, s_under), BLACK))
    for name, (x0, x1, y0, y1) in SWITCH_PORTS.items():
        board.append((f"switch {name}", box(sx + x0, sx + x1, sy + y0, sy + y1, s_top, s_top + SWITCH_PLUG_TALL), WHITE))

    def outline(x0, x1, y0, y1):
        """A rectangle of the W5500 board's frame, as chassis x0, x1, y0, y1."""
        (p, q), (r, t) = ada(x0, y0), ada(x1, y1)
        return min(p, r), max(p, r), min(q, t), max(q, t)

    bx0, bx1, by0, by1 = outline(0, ADA_L, 0, ADA_W)
    blank = box(bx0, bx1, by0, by1, a_under, a_top)
    blank = blank.cut(cq.Workplane("XY").workplane(offset=a_under - 1).pushPoints(ada_holes)
                      .circle(1.25).extrude(ADA_THICK + 2))
    board.append(("w5500 board", blank, BLACK))
    jx0, jx1, jy0, jy1 = outline(*ADA_JACK)
    board.append(("w5500 rj45", box(jx0, jx1, jy0, jy1, a_top, a_top + ADA_JACK_TALL), STEEL))
    hx0, hx1, hy0, hy1 = outline(*ADA_HEADER)
    board.append(("w5500 header", box(hx0, hx1, hy0, hy1, a_top, a_top + ADA_HEADER_TALL), BLACK))

    # The room the leads need, drawn as parts so that nothing is put in their way: the plug
    # in the W5500's jack and its wires' bend, and the side-entry plugs in the switch's
    # ports that have one, each with the bend of its wires.
    mid_jack = (jy0 + jy1) / 2
    out0, out1 = (w + 0.3, mouth_x) if ADA_FACES < 0 else (mouth_x, L - w - 0.3)
    board.append((f"{ROOM} rj45 plug and its wires", box(out0, out1, mid_jack - 6.5, mid_jack + 6.5,
                                                        a_top + 0.8, a_top + 11.0), WHITE))
    edge = {"RJ5 (to the W5500)": (0, 0, SWITCH, SWITCH + SIDE_PLUG),
            "RJ4 (ix A)": (-SIDE_PLUG, 0, 0, 0), "RJ2 (ix B)": (SWITCH, SWITCH + SIDE_PLUG, 0, 0),
            "RJ3 (spare)": (0, 0, -min(SIDE_PLUG, FRONT_ROOM - 0.5), 0)}
    for name, (ex0, ex1, ey0, ey1) in edge.items():
        x0, x1, y0, y1 = SWITCH_PORTS[name]
        if ex0 or ex1:
            x0, x1 = ex0, ex1
        else:
            y0, y1 = ey0, ey1
        board.append((f"{ROOM} plug in {name}", box(sx + x0, sx + x1, sy + y0, sy + y1, s_top, plug_top), WHITE))

    jack = _harting()
    # The model's x across the wall, its y up, its z out through the wall: a turn, not a
    # mirror, at each end.
    for name, matrix, at in (("ix A", ((0, 0, -1), (-1, 0, 0), (0, 1, 0)), (w + FACE, jack_y, JACK_Z)),
                             ("ix B", ((0, 0, 1), (1, 0, 0), (0, 1, 0)), (L - w - FACE, jack_y, JACK_Z))):
        if jack is not None:
            board.append((f"{name} jack", _placed(jack, matrix, at), STEEL))
        else:
            x0, x1 = (w, w + HOOD_DEEP) if name == "ix A" else (L - w - HOOD_DEEP, L - w)
            board.append((f"{name} jack", box(x0 + 0.01, x1, jack_y - HOOD_W / 2, jack_y + HOOD_W / 2,
                                              JACK_Z - HOOD_H / 2, JACK_Z + HOOD_H / 2), STEEL))

    notes = [
        "The ix jacks first, before the switch. Solder each jack's wires and close its hood, then push it through its cutout from inside, latches up and down, until it clicks and the hood's face is against the wall. It sits on a pad. To take it out later, lift the switch off its posts, press both metal latches in from outside and push the jack back.",
        "The cutout is HARTING's for a 2.0 mm panel, 0.1 mm larger each side for printing. If a jack is tight, file the opening; if it is loose, the wall printed thin.",
        f"Each jack's wires leave the back of its hood, rise, and run outward over the hood's top to the plug in the switch's side port: there is {OVER_HOODS:.1f} mm between the hood and the switch board for them. Thin crimp wires, not a jacketed cable.",
        f"The switch board goes on last, on four {stand_switch:.1f} mm posts, with four M2 x 6 self-tapping screws. The posts are where a product photo puts the holes (34.2 by 34.7 mm apart): if a screw will not find its post, measure the board and change SWITCH_HOLES.",
        "Four M2.5 x 6 screws hold the W5500 board across the back, from Adafruit's own hole positions.",
        f"The lead from the switch's RJ5 to the W5500's jack has {RJ45_ROOM:.1f} mm from the jack's mouth to the wall: an RJ45 plug with no boot, its wires bent away straight behind it. A shop patch cable's boot will not fit. Cut a short patch cable: keep its plug, strip the jacket close behind it, and crimp the wires into a Molex 51021-0800 housing.",
        "Ports: ix A to RJ4 and ix B to RJ2; RJ5 to the W5500's jack; RJ3 spare, its lead out through the front wall.",
        "Power cables come in by the notch beside each jack; on the right it is by the switch's power port. The W5500's wires and power in leave by the notch in the wall at the pin header's end.",
        "Assumed from a photo, and what to measure first: which way the switch's ports take their plugs (from the side, as drawn), how tall its transformers are (4.5 mm) and its plugs (4 mm). A plug that goes in from the top needs more room over the switch than the 3.4 mm left.",
        "Not known yet: how warm the switch runs closed in. Vent slots are in both side walls beside it and in the front wall.",
    ]
    return Design("uni-mod", "Uni-mod (LX-SG401 switch, Adafruit W5500, two HARTING ix jacks)", case, tray,
                  case.lid(), board, notes)
