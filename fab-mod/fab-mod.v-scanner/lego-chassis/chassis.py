"""The chassis of the Fab-mod, scanner version: a Waveshare Bus Servo Adapter (A).

`design()` returns the tray, the lid, and a stand-in for the board that is used to check
nothing collides and to show the board in the assembly view.

Every position here is the maker's own: it was read out of their STEP model, kept in
`../sources/Bus Servo Adapter (A)_3D.zip`, on 2026-12-18. The model agrees with their
outline drawing (42.00 by 33.00 mm, holes 37.00 by 28.00 mm apart). Board frame, as in
the model: x along the 42 mm edge, y from the edge with the power jack, the screw
terminal and USB-C to the edge with the two servo connectors and the UART pins; z from
the top of the board.

What is not the maker's: the size of each plug. Those are usual sizes.
"""
from __future__ import annotations

import cadquery as cq

from lego import BLACK, GREEN, STEEL, WHITE, YELLOW, Case, Design, box, rod_y

LENGTH, WIDTH, THICK = 42.0, 33.0, 1.6
HOLES = ((2.5, 2.5), (39.5, 2.5), (2.5, 30.5), (39.5, 30.5))   # 2.5 mm across

#: name: (x0, x1, y0, y1, height over the board). The model's own bounding boxes.
PARTS = {
    "power jack":     (5.21, 14.61, -0.51, 13.49, 11.0),
    "screw terminal": (16.85, 24.85, -0.55, 6.25, 8.4),
    "usb-c":          (27.64, 36.58, -0.80, 6.90, 3.25),
    "servo 1":        (5.53, 15.53, 27.84, 32.74, 5.9),
    "servo 2":        (17.47, 27.47, 27.84, 32.74, 5.9),
    "uart pins":      (29.42, 36.82, 30.25, 32.58, 9.0),
    "jumpers":        (33.23, 38.09, 14.70, 22.11, 9.0),
}
JACK_X, JACK_Z = 9.71, 6.50       # the barrel's axis
TERMINAL_X = (19.10, 22.60)       # the two wire holes, 1.9 mm over the board
USB_C_X, USB_C_Z = 32.11, 1.67    # the middle of the socket's mouth


def design():
    """6 by 5 studs, 10 plates tall.

    The height is for a 2.54 mm jumper wire on the UART pins: its housing ends 16.5 mm
    over the board, and the wire needs 3 mm more to turn.
    """
    case = Case(6, 5, 10, snap=0.40, ridges=[(8.0, 40.0)],
                ridges_far=[(4.0, 9.4), (17.4, 21.4), (40.0, 44.0)])
    L, W, w = case.L, case.W, case.wall
    bx = (L - LENGTH) / 2
    by = w + 1.0                 # the sockets stand 0.8 mm out past their edge of the board
    stand = 3.0                  # the jack's legs reach 2.0 mm under the board
    zb = case.floor + stand      # underside of the board
    top = zb + THICK

    tray = case.pry_notch(case.tray())

    # Four standoffs under the mounting holes. An M2.5 screw cuts its own thread in the
    # 2.1 mm pilot hole, which goes on through the floor, so a screw cannot bottom out.
    holes = [(bx + x, by + y) for x, y in HOLES]
    tray = tray.union(cq.Workplane("XY").workplane(offset=case.floor - 0.01)
                      .pushPoints(holes).circle(2.6).extrude(stand + 0.01))
    tray = tray.cut(cq.Workplane("XY").workplane(offset=case.fit["socket_depth"] - 0.3)
                    .pushPoints(holes).circle(1.05).extrude(zb))

    # The wall with the power jack, the screw terminal and USB-C. Each socket's mouth is
    # about 2.3 mm behind the outside of the wall, so each opening takes a plug's grip.
    tray = tray.cut(rod_y(bx + JACK_X, top + JACK_Z, 6.0, -1, w + 0.01))           # a barrel plug up to 12 mm
    tray = tray.cut(box(bx + TERMINAL_X[0] - 1.5, bx + TERMINAL_X[1] + 1.5, -1, w + 0.01,
                        top + 0.4, top + 4.2))                                      # two wires
    tray = tray.cut(box(bx + USB_C_X - 6.5, bx + USB_C_X + 6.5, -1, w + 0.01,
                        top + USB_C_Z - 3.8, top + USB_C_Z + 3.8))                  # a grip up to 13 by 7.6 mm

    # The other wall: a notch beside each servo connector and beside the UART pins. The
    # plugs go in from above with the lid off; each cable then lies in its notch.
    for name in ("servo 1", "servo 2", "uart pins"):
        x0, x1 = PARTS[name][:2]
        middle = bx + (x0 + x1) / 2
        tray = tray.cut(box(middle - 3.0, middle + 3.0, W - w - 0.01, W + 1, 20.5, case.rim_z + 1))

    def part(name):
        x0, x1, y0, y1, tall = PARTS[name]
        return box(bx + x0, bx + x1, by + y0, by + y1, top, top + tall)

    colours = {"power jack": BLACK, "screw terminal": GREEN, "usb-c": STEEL, "servo 1": WHITE,
               "servo 2": WHITE, "uart pins": BLACK, "jumpers": YELLOW}
    blank = box(bx, bx + LENGTH, by, by + WIDTH, zb, top)
    blank = blank.cut(cq.Workplane("XY").workplane(offset=zb - 1).pushPoints(holes).circle(1.25).extrude(THICK + 2))
    board = [("board", blank, BLACK)] + [(name, part(name), colours[name]) for name in PARTS]
    board.append(("jack legs", box(bx + 8.2, bx + 11.2, by + 7.0, by + 13.4, zb - 2.0, zb), STEEL))
    notes = [
        "Four M2.5 x 6 screws hold the board to the standoffs. They cut their own thread. Not longer: a longer screw comes out under the floor, where a stud goes.",
        "The board's holes are 2.5 mm, so an M2.5 screw is a close fit in them. If one will not pass, the standoffs have to be redrawn for M2 screws (a 1.7 mm pilot hole): an M2 screw does not hold in these.",
        "Set the A/B jumpers before closing the lid: A for the UART pins, B for USB.",
        "Plug the servo leads and the UART wires in from above, lay each in its notch, then close the lid.",
        "The screw terminal's two screws are reached from above, with the lid off.",
    ]
    return Design("bus-servo-adapter", "Fab-mod V.Scanner (Waveshare Bus Servo Adapter A)", case, tray,
                  case.lid(), board, notes)
