"""Three cases that plug into LEGO-compatible bricks, and a coupon to try the fit.

Each function returns a `Design`: the tray, the lid, and a rough stand-in for the board
that is used to check nothing collides and to show the board in the assembly view.

Where a number comes from is said beside it. "Drawing" is the maker's dimension drawing
(see README.md). "Estimate" was read off a photograph or is a usual size for that kind of
connector, and has not been measured on a board.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cadquery as cq

from lego import Case, box, brick, rod_y


@dataclass
class Design:
    name: str
    title: str
    case: Case
    tray: cq.Workplane
    lid: cq.Workplane
    board: list = field(default_factory=list)   # (name, solid, colour)
    notes: list = field(default_factory=list)


GREEN, STEEL, BLACK, YELLOW = (0.05, 0.42, 0.2), (0.75, 0.76, 0.78), (0.12, 0.12, 0.13), (0.9, 0.75, 0.1)


def _vents(tray, case, xs, z0, z1, *, near=False, far=False, width=2.0):
    """Upright slots through the long walls. A 2 mm top bridges without support."""
    for x in xs:
        if near:
            tray = tray.cut(box(x, x + width, -1, case.wall + 0.01, z0, z1))
        if far:
            tray = tray.cut(box(x, x + width, case.W - case.wall - 0.01, case.W + 1, z0, z1))
    return tray


# --------------------------------------------------------------------------------------
# Raspberry Pi 4 Model B
# --------------------------------------------------------------------------------------
def pi4b():
    """12 by 8 studs, three bricks tall.

    Board frame (drawing): x along the 85 mm edge from the microSD end to the USB end,
    y from the edge with USB-C, HDMI and audio to the edge with the GPIO header.
    """
    case = Case(12, 8, 9, snap=0.40, ridges=[(24.0, 72.0)])
    L, W, w = case.L, case.W, case.wall
    bx = L - w - 0.6 - 85.0      # the USB end sits 0.6 mm from the inside of its wall
    by = w + 0.6                 # and the USB-C edge 0.6 mm from its wall
    stand = 3.0                  # room under the board for solder joints and the microSD slot
    zb = case.floor + stand      # underside of the board
    top = zb + 1.5               # top of the board (estimate: about 1.4 mm thick)

    tray = case.pry_notch(case.tray())

    # Four standoffs under the mounting holes (drawing: 3.5 mm in from the edges, 58 by
    # 49 mm apart, 2.7 mm holes in 6 mm pads). An M2.5 screw cuts its own thread in the
    # 2.1 mm pilot hole.
    holes = [(bx + x, by + y) for x, y in ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5))]
    tray = tray.union(cq.Workplane("XY").workplane(offset=case.floor - 0.01)
                      .pushPoints(holes).circle(3.0).extrude(stand + 0.01))
    tray = tray.cut(cq.Workplane("XY").workplane(offset=case.floor - 0.8)
                    .pushPoints(holes).circle(1.05).extrude(stand + 0.9))

    # The USB-C, HDMI and audio wall. Centres along x from the drawing: 11.2, 26.0, 39.5
    # and 54.0. The openings are sized for a plug's moulded grip, not for the socket,
    # because the sockets sit up to 1.6 mm behind the outside of the wall.
    tray = tray.cut(box(bx + 4.7, bx + 17.7, -1, w + 0.01, top - 2.0, top + 5.2))    # USB-C
    tray = tray.cut(box(bx + 19.5, bx + 46.0, -1, w + 0.01, top - 2.5, top + 5.5))   # both micro HDMI
    tray = tray.cut(rod_y(bx + 54.0, top + 3.0, 4.2, -1, w + 0.01))                  # audio

    # The USB and Ethernet end: one opening for all three, open to the top, so the board
    # can be tilted in. Drawing: centres at y 9, 27 and 45.75; 16 and 13.5 mm tall.
    tray = tray.cut(box(L - w - 0.01, L + 1, by + 1.0, by + 54.75, top - 0.3, case.rim_z + 1))

    # The microSD end: a slot to reach the card with tweezers. The card is under the
    # board, centred on the width (drawing: the display connector above it is at y 28).
    tray = tray.cut(box(-1, w + 0.01, by + 20.0, by + 36.0, case.floor + 0.8, top + 1.8))

    # Air: the Pi 4 runs warm in a closed box.
    xs = [14.0 + 6.0 * n for n in range(12)]
    tray = _vents(tray, case, xs, 10.0, 22.0, far=True)
    tray = _vents(tray, case, xs, 15.5, 22.0, near=True)

    def part(x0, x1, y0, y1, z0, z1):
        return box(bx + x0, bx + x1, by + y0, by + y1, top + z0, top + z1)

    board = [
        ("board", box(bx, bx + 85, by, by + 56, zb, zb + 1.4), GREEN),
        ("usb 2", part(70.5, 88.0, 9 - 6.6, 9 + 6.6, 0, 16.0), STEEL),
        ("usb 3", part(70.5, 88.0, 27 - 6.6, 27 + 6.6, 0, 16.0), STEEL),
        ("ethernet", part(66.5, 88.0, 45.75 - 8.0, 45.75 + 8.0, 0, 13.5), STEEL),
        ("usb-c", part(11.2 - 4.5, 11.2 + 4.5, -1.0, 6.5, 0, 3.2), STEEL),
        ("hdmi 0", part(26.0 - 3.3, 26.0 + 3.3, -1.5, 6.0, 0, 3.0), STEEL),
        ("hdmi 1", part(39.5 - 3.3, 39.5 + 3.3, -1.5, 6.0, 0, 3.0), STEEL),
        ("audio", part(54.0 - 3.5, 54.0 + 3.5, 0.0, 12.0, 0, 6.0), BLACK),
        ("audio barrel", rod_y(bx + 54.0, top + 3.0, 3.0, by - 2.5, by), BLACK),
        ("gpio", part(32.5 - 25.4, 32.5 + 25.4, 52.5 - 2.5, 52.5 + 2.5, 0, 8.5), BLACK),
        ("microsd", box(bx - 2.5, bx + 12.0, by + 28 - 5.5, by + 28 + 5.5, zb - 1.5, zb), STEEL),
    ]
    notes = [
        "Four M2.5 x 6 screws hold the board to the standoffs. They cut their own thread.",
        "Tilt the board in: USB-C, HDMI and audio into their openings first, then lower the USB end.",
        "The microSD card is reached with tweezers through the slot, or with the lid off.",
        "The GPIO header is closed in. Nothing is cut for a ribbon cable or a camera cable.",
    ]
    return Design("pi4b", "Raspberry Pi 4 Model B", case, tray, case.lid(), board, notes)


# --------------------------------------------------------------------------------------
# Waveshare RP2350-USB-A
# --------------------------------------------------------------------------------------
def rp2350_usb_a():
    """5 by 3 studs, two bricks tall.

    Board frame (drawing): 33.0 by 17.5 mm, 2 mm corners. x from the USB-C end to the
    USB-A end. Nine pads a side, 2.54 mm apart, the first 2.88 mm from the USB-C end.
    The board has no mounting holes, so it lies in a cradle: two ribs under its middle,
    two pads under its USB-A corners, and stops at both ends.
    """
    case = Case(5, 3, 6, snap=0.32, ridges=[(8.0, 23.0)])
    L, W, w = case.L, case.W, case.wall
    bx = w + 0.3                 # the USB-C end sits 0.3 mm from the inside of its wall
    by = (W - 17.5) / 2
    lift = 2.0                   # room under the board for the connectors' legs
    zb = case.floor + lift
    top = zb + 1.2               # estimate: the board is 1.0 to 1.2 mm thick

    tray = case.pry_notch(case.tray(), width=8.0)

    # Ribs under the middle strip, clear of the pad rows and of the USB-A legs (estimate:
    # the USB-A socket starts about 24 mm from the USB-C end).
    for x in (6.0, 18.0):
        tray = tray.union(box(bx + x - 0.8, bx + x + 0.8, by + 3.25, by + 14.25, case.floor - 0.01, zb))
    # Pads under the two corners at the USB-A end, where a plug is pushed down.
    for y0, y1 in ((w - 0.01, by + 1.2), (by + 17.5 - 1.2, W - w + 0.01)):
        tray = tray.union(box(bx + 27.5, bx + 32.0, y0, y1, case.floor - 0.01, zb))
    # Ribs on the walls that keep the board central, placed between pads.
    for x in (2.88 + 2.54 * 1.5, 2.88 + 2.54 * 6.5):
        tray = tray.union(box(bx + x - 0.5, bx + x + 0.5, w - 0.01, by - 0.2, case.floor - 0.01, top + 1.5))
        tray = tray.union(box(bx + x - 0.5, bx + x + 0.5, by + 17.7, W - w + 0.01, case.floor - 0.01, top + 1.5))
    # Stops at the USB-A end, outside the opening: they catch the rounded corners when a
    # plug is pulled out.
    for y0, y1 in ((w - 0.01, by + 0.65), (by + 17.5 - 0.65, W - w + 0.01)):
        tray = tray.union(box(bx + 32.7, L - w + 0.01, y0, y1, case.floor - 0.01, top + 1.5))

    # USB-C: centred on the width (drawing). Sized for the plug's grip.
    tray = tray.cut(box(-1, w + 0.01, W / 2 - 6.5, W / 2 + 6.5, top - 2.0, top + 5.2))
    # USB-A: 13.1 mm wide, centred (drawing). The socket's mouth is about 1.5 mm behind
    # the outside of the wall, so the opening takes a plug's grip up to 16 by 8 mm.
    tray = tray.cut(box(L - w - 0.01, L + 1, W / 2 - 8.1, W / 2 + 8.1, top - 0.8, top + 7.8))
    # Wires leave through a notch at the top of one wall, and are held by the lid.
    tray = tray.cut(box(25.5, 33.5, W - w - 0.01, W + 1, top + 1.0, case.rim_z + 1))

    def part(x0, x1, y0, y1, z0, z1):
        return box(bx + x0, bx + x1, by + y0, by + y1, zb + 1.0 + z0, zb + 1.0 + z1)

    board = [
        ("board", box(bx, bx + 33.0, by, by + 17.5, zb, zb + 1.0).edges("|Z").fillet(2.0), GREEN),
        ("usb-c", part(-1.8, 5.5, 8.75 - 4.47, 8.75 + 4.47, 0, 3.2), STEEL),
        ("usb-a", part(24.2, 34.0, 8.75 - 6.56, 8.75 + 6.56, 0, 7.0), STEEL),
    ]
    notes = [
        "The board is not screwed down: it lies in the cradle and the lid keeps it there.",
        "Solder wires to the pads, not pin headers: there is no room for a header's plug.",
        "How far each connector overhangs the board is an estimate from the photograph.",
    ]
    return Design("rp2350-usb-a", "Waveshare RP2350-USB-A", case, tray, case.lid(), board, notes)


# --------------------------------------------------------------------------------------
# Waveshare RP2350-POE-ETH
# --------------------------------------------------------------------------------------
def rp2350_poe_eth():
    """9 by 4 studs, 8 plates tall.

    Board frame (drawing): 63.0 by 21.0 mm, 65.88 mm with the Ethernet socket's overhang.
    x from the USB-C end to the Ethernet end. Sixteen pads a side, 2.54 mm apart, the
    first 1.35 mm from the USB-C end. The socket is 16 mm wide, 2.45 mm from one edge.
    Its two holes beside the PoE header hold the PoE module's rivets, so the board lies
    in a cradle like the USB-A board.
    """
    case = Case(9, 4, 8, snap=0.40, ridges=[(16.0, 44.0)])
    L, W, w = case.L, case.W, case.wall
    bx = L - 2.88 - 63.0         # the Ethernet socket's mouth is flush with the outside
    by = (W - 21.0) / 2
    lift = 2.2                   # room under the board for the Ethernet socket's legs
    zb = case.floor + lift
    top = zb + 1.6               # estimate: a 1.6 mm board

    tray = case.pry_notch(case.tray(), width=8.0)

    # Ribs under the middle strip, clear of the pad rows and of the socket.
    for x in (8.0, 24.0, 38.0):
        tray = tray.union(box(bx + x - 0.8, bx + x + 0.8, by + 4.5, by + 16.5, case.floor - 0.01, zb))
    # Posts beside the board that keep it central, placed between pads.
    for x in (1.35 + 2.54 * 1.5, 1.35 + 2.54 * 13.5):
        tray = tray.union(box(bx + x - 1.0, bx + x + 1.0, w - 0.01, by - 0.2, case.floor - 0.01, top + 1.5))
        tray = tray.union(box(bx + x - 1.0, bx + x + 1.0, by + 21.2, W - w + 0.01, case.floor - 0.01, top + 1.5))
    # Stops at the USB-C end, outside the plug's grip: they take the push of an Ethernet plug.
    for y0, y1 in ((by, by + 3.0), (by + 18.0, by + 21.0)):
        tray = tray.union(box(w - 0.01, bx - 0.2, y0, y1, case.floor - 0.01, top + 1.5))
    # Stops at the Ethernet end, beside the socket: they take the pull.
    for y0, y1 in ((by, by + 1.9), (by + 19.0, by + 21.0)):
        tray = tray.union(box(bx + 63.2, L - w + 0.01, y0, y1, case.floor - 0.01, top + 1.5))

    # USB-C: centred on the width (drawing). The socket is about 5 mm behind the outside
    # of the wall, so the opening is sized for the plug's grip.
    tray = tray.cut(box(-1, w + 0.01, by + 10.5 - 6.75, by + 10.5 + 6.75, top - 2.2, top + 5.4))
    # Ethernet: a slot open to the top, so the board drops in.
    tray = tray.cut(box(L - w - 0.01, L + 1, by + 10.45 - 8.3, by + 10.45 + 8.3, top - 0.3, case.rim_z + 1))
    # Wires leave through a notch beside the socket.
    tray = tray.cut(box(47.0, 59.0, W - w - 0.01, W + 1, top + 1.0, case.rim_z + 1))
    # Air, for the PoE module.
    tray = _vents(tray, case, [14.0 + 6.0 * n for n in range(6)], 10.5, 18.0, near=True)

    def part(x0, x1, y0, y1, z0, z1):
        return box(bx + x0, bx + x1, by + y0, by + y1, top + z0, top + z1)

    board = [
        ("board", box(bx, bx + 63.0, by, by + 21.0, zb, top), GREEN),
        ("usb-c", part(-1.0, 6.3, 10.5 - 4.48, 10.5 + 4.48, 0, 3.2), STEEL),
        ("ethernet", part(44.5, 65.88, 10.45 - 8.0, 10.45 + 8.0, 0, 13.5), STEEL),
        ("poe header", part(41.0, 43.5, 10.5 - 7.6, 10.5 + 7.6, 0, 8.5), YELLOW),
    ]
    notes = [
        "The board is not screwed down: it lies in the cradle and the lid keeps it there.",
        "The PoE module fits under the lid on its header (estimate: 12 mm tall with the module).",
        "Solder wires to the pads, not pin headers: a header's plug does not fit under the lid.",
        "The socket's height (13.5 mm) and the USB-C overhang are estimates.",
    ]
    return Design("rp2350-poe-eth", "Waveshare RP2350-POE-ETH", case, tray, case.lid(), board, notes)


def coupon():
    """A 2 by 4 brick, two plates tall: ten minutes of printing to try the fit."""
    return brick(4, 2, 2)


ALL = (pi4b, rp2350_usb_a, rp2350_poe_eth)
