"""The chassis of the Fab-mod, USB version: a Waveshare RP2350-USB-A.

`design()` returns the tray, the lid, two spring bars, and a rough stand-in for the board
that is used to check nothing collides and to show the board in the assembly view.

Where a number comes from is said beside it. "Drawing" is the maker's outline drawing,
kept in `../sources/RP2350-USB-A-details-9.jpg`. "Photograph" was read off the maker's
product photographs (https://www.waveshare.com/rp2350-usb-a.htm, 2026-12-18). "Estimate"
is a usual size for that kind of part. None of these was measured on a board.

Second design, 2026-12-18. The first (5 by 3 studs, 6 plates) was printed and the board
was loose in it: it lay between stops with nothing to keep it down, and its rounded
corners met flat stops. This one clamps it.
"""
from __future__ import annotations

import cadquery as cq

from lego import BLACK, GREEN, STEEL, Bar, Case, Design, box

LENGTH, WIDTH, CORNER = 33.0, 17.5, 2.0   # drawing
THICK = 1.1          # photograph: a thin board, 1.0 to 1.2 mm. The bars take up 0.8 to 1.6
USB_C_OUT = 1.8      # drawing: how far the USB-C socket stands out past its end of the board
USB_C_TALL = 3.2     # estimate: the usual socket
USB_A_OUT = 0.5      # drawing: how far the USB-A socket stands out past its end
USB_A_WIDE = 13.12   # drawing: 17.50 less 2.19 a side
USB_A_TALL = 7.0     # estimate: the usual socket


def outline(bx, by, grow, z0, z1):
    """The board's outline with its round corners, grown by `grow` on every side."""
    return (cq.Workplane("XY").box(LENGTH + 2 * grow, WIDTH + 2 * grow, z1 - z0, centered=False)
            .edges("|Z").fillet(CORNER + grow).translate((bx - grow, by - grow, z0)))


def design():
    """5 by 3 studs, 7 plates tall.

    Board frame (drawing): x from the USB-C end to the USB-A end, nine pads a side,
    2.54 mm apart, the first 2.88 mm from the USB-C end. The underside is bare
    (photograph), but for the tabs of the two sockets near the ends.
    """
    case = Case(5, 3, 7, snap=0.32, ridges=[(10.0, 30.0)],
                ridges_far=[(4.0, 13.5), (24.5, 35.5)])
    L, W, w = case.L, case.W, case.wall
    bx = L - w - 0.15 - LENGTH   # the USB-A end lies against its wall, so any plug reaches the socket
    by = (W - WIDTH) / 2
    lift = 2.0                   # room under the board for the sockets' tabs
    zb = case.floor + lift       # underside of the board
    top = zb + THICK             # top of the board, as drawn
    guard = top + 2.0            # top of what stands beside the board

    tray = case.pry_notch(case.tray(), width=8.0)

    # What the board lies on: two ribs under its middle, and a pad under each edge at the
    # USB-A end, clear of the socket's tabs (photograph: 4 mm in from the edges).
    for x in (6.0, 18.0):
        tray = tray.union(box(bx + x - 0.8, bx + x + 0.8, by + 3.25, by + 14.25, case.floor - 0.01, zb))
    for y0, y1 in ((w - 0.01, by + 1.2), (by + WIDTH - 1.2, W - w + 0.01)):
        tray = tray.union(box(bx + 26.5, L - w + 0.01, y0, y1, case.floor - 0.01, zb))

    # What keeps it from sliding: a pocket in the shape of the board, 0.15 mm larger a
    # side. It is made of four corner pieces, so no pad has plastic beside it. The round
    # corners of the board sit in round corners, and a plug that is pushed in or pulled
    # out presses the board into them, not along a flat stop.
    for y0, y1 in ((w - 0.01, by + 1.45), (by + WIDTH - 1.45, W - w + 0.01)):
        tray = tray.union(box(w - 0.01, bx + 1.9, y0, y1, case.floor - 0.01, guard))          # USB-C end
    for y0, y1 in ((w - 0.01, by + 0.9), (by + WIDTH - 0.9, W - w + 0.01)):
        tray = tray.union(box(bx + 25.0, L - w + 0.01, y0, y1, zb - 0.01, guard))             # USB-A end
    tray = tray.cut(outline(bx, by, 0.15, zb, guard + 1))
    # The pocket is wider at its top, to lead the board in.
    tray = tray.cut(outline(bx, by, 0.6, top + 0.9, guard + 1)
                    .intersect(box(w, L - w, w, W - w, 0, guard + 2)))

    # USB-C: the socket's mouth is about 3 mm behind the outside of the wall, so the
    # opening takes a plug's moulded grip, up to 14 by 8.8 mm.
    tray = tray.cut(box(-1, w + 0.01, W / 2 - 7.0, W / 2 + 7.0, top - 2.6, top + 6.2))
    # USB-A: the socket's mouth is 1.7 mm behind the outside of the wall. The opening is
    # as wide as the first design's, which the socket and its plastic frame went through
    # (photograph: the frame is about 15 mm wide), and takes a plug's grip up to 16.6 by
    # 8.8 mm. Its height leaves room for a board up to 1.6 mm thick.
    tray = tray.cut(box(L - w - 0.01, L + 1, W / 2 - 8.3, W / 2 + 8.3, zb + 0.2, zb + 1.6 + USB_A_TALL + 0.4))
    # Wires leave through a notch in one wall, between the two bars and under the lid.
    tray = tray.cut(box(15.0, 23.0, W - w - 0.01, W + 1, case.lid_z - 4.0, case.rim_z + 1))

    # What keeps it down: a spring bar across each socket.
    bars = [Bar(case, bx + 3.2, top + USB_C_TALL, 0.9),
            Bar(case, bx + 29.0, top + USB_A_TALL, 0.9)]
    for bar in bars:
        tray = bar.slots(tray)

    def part(x0, x1, y0, y1, z0, z1):
        return box(bx + x0, bx + x1, by + y0, by + y1, top + z0, top + z1)

    middle = WIDTH / 2
    board = [
        ("board", box(bx, bx + LENGTH, by, by + WIDTH, zb, top).edges("|Z").fillet(CORNER), GREEN),
        ("usb-c", part(-USB_C_OUT, 5.5, middle - 4.47, middle + 4.47, 0, USB_C_TALL), STEEL),
        ("usb-a", part(24.2, LENGTH + USB_A_OUT, middle - USB_A_WIDE / 2, middle + USB_A_WIDE / 2,
                       0, USB_A_TALL), STEEL),
        ("chip", part(11.5, 18.5, middle - 3.5, middle + 3.5, 0, 0.9), BLACK),
    ]
    notes = [
        "Put the board in USB-A end first, tilted a little, then lower the USB-C end into the pocket.",
        "Push a bar through each pair of slots, from either side. Press its leading end down as it comes off the socket, so that it finds the slot in the other wall, and push until it clicks in flush.",
        "A bar bows up about half a millimetre over its socket. A board up to 1.6 mm thick still fits under it.",
        "To take a bar out, push its end with a small screwdriver from the other side.",
        "Solder wires to the pads, not pin headers: there is no room under the board for pins.",
        "If the board will not go down into the pocket, scrape the pocket's corners: it is drawn 0.15 mm larger a side.",
    ]
    return Design("rp2350-usb-a", "Fab-mod V.USB (Waveshare RP2350-USB-A)", case, tray, case.lid(),
                  board, notes, bars)
