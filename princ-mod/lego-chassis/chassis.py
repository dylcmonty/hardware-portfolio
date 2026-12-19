"""The chassis of the principal module: a Raspberry Pi 4 Model B.

`design()` returns the tray, the lid, and a rough stand-in for the board that is used to
check nothing collides and to show the board in the assembly view.

Where a number comes from is said beside it. "Drawing" is the maker's mechanical drawing:
https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf (read
2026-12-17). "Estimate" was read off a photograph or is a usual size for that kind of
connector, and has not been measured on a board.

Printed on 2026-12-17 as it is here.
"""
from __future__ import annotations

import cadquery as cq

from lego import BLACK, GREEN, STEEL, Case, Design, box, rod_y, vents


def design():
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
    tray = vents(tray, case, xs, 10.0, 22.0, far=True)
    tray = vents(tray, case, xs, 15.5, 22.0, near=True)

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
