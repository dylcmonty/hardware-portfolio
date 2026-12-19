"""The chassis of the Fab-mod, Ethernet version: a Waveshare RP2350-POE-ETH.

`design()` returns the tray, the lid, two spring bars, and a rough stand-in for the board
that is used to check nothing collides and to show the board in the assembly view.

Where a number comes from is said beside it. "Drawing" is the maker's outline drawing,
kept in `../sources/`. "Photograph" was read off the maker's product photographs
(https://www.waveshare.com/rp2350-poe-eth.htm, 2026-12-18). "Estimate" is a usual size
for that kind of part. None of these was measured on a board.

Second design, 2026-12-18. The first (9 by 4 studs, 8 plates) was printed and the board
was loose in it: it lay between stops with nothing to keep it down, on ribs that ran
under the parts on its underside. This one carries it by its edges and clamps it.
"""
from __future__ import annotations

from lego import BLACK, GREEN, STEEL, YELLOW, Bar, Case, Design, box, vents

LENGTH, WIDTH = 63.0, 21.0    # drawing
THICK = 1.1                   # photograph: a thin board, 1.0 to 1.2 mm. The bars take up 0.8 to 1.6
PAD_0, PITCH = 1.35, 2.54     # drawing: sixteen pads a side, the first this far from the USB-C end
USB_C_OUT = 1.6               # drawing: how far the USB-C socket stands out past its end of the board
USB_C_TALL = 3.2              # estimate: the usual socket
RJ45_X, RJ45_OUT = 42.25, 2.88   # drawing: where the Ethernet socket starts, and its overhang (65.88 less 63.00)
RJ45_Y, RJ45_WIDE = 2.45, 16.0   # drawing
RJ45_TALL = 13.5              # estimate: the usual height of a shielded socket this size


def design():
    """9 by 4 studs, 9 plates (three bricks) tall.

    Board frame (drawing): x from the USB-C end to the Ethernet end. The underside
    carries the Ethernet chip, a memory chip and the socket's pins along its middle
    (photograph), so the board is held by its edges only: under the gaps between pads,
    and under the bare margins beside the socket.
    """
    case = Case(9, 4, 9, snap=0.40, ridges=[(16.0, 56.0)],
                ridges_far=[(12.0, 34.0), (50.0, 57.0)])
    L, W, w = case.L, case.W, case.wall
    bx = L - RJ45_OUT - LENGTH   # the Ethernet socket's mouth is flush with the outside
    by = (W - WIDTH) / 2
    lift = 2.2                   # room under the board for the socket's pins and the chips
    zb = case.floor + lift       # underside of the board
    top = zb + THICK             # top of the board, as drawn
    guard = top + 2.0            # top of what stands beside the board
    side = 0.15                  # room between the board and what stands beside it

    tray = case.pry_notch(case.tray(), width=8.0)

    def both_sides(tray, x0, x1, reach, z1):
        """A block from each long wall to `reach` mm inside the board's edge (less than
        nothing: that far outside it), from the floor up to z1."""
        tray = tray.union(box(x0, x1, w - 0.01, by + reach, case.floor - 0.01, z1))
        return tray.union(box(x0, x1, by + WIDTH - reach, W - w + 0.01, case.floor - 0.01, z1))

    # Teeth between pads: each carries the board's edge and stands beside it.
    for gap in (0, 7, 14):
        x = bx + PAD_0 + PITCH * (gap + 0.5)
        tray = both_sides(tray, x - 0.5, x + 0.5, 2.3, zb)
        tray = both_sides(tray, x - 0.5, x + 0.5, -side, guard)
    # Beside the Ethernet socket the board has a bare margin 2.45 mm wide on each side.
    tray = both_sides(tray, bx + 48.0, L - w + 0.01, 2.2, zb)
    tray = both_sides(tray, bx + 48.0, L - w + 0.01, -side, guard)
    # Stops past both ends, on the straight part of each end's edge. They take the push
    # and the pull of a plug. The ones at the USB-C end leave the plug's grip its room.
    tray = both_sides(tray, bx + LENGTH + side, L - w + 0.01, RJ45_Y - 0.3, guard)
    tray = both_sides(tray, w - 0.01, bx - side, 3.4, guard)
    # Wider at the top, to lead the board in.
    tray = tray.cut(box(bx - 0.6, min(bx + LENGTH + 0.6, L - w), by - 0.6, by + WIDTH + 0.6,
                        top + 0.9, guard + 1))

    # USB-C: the socket's mouth is about 4 mm behind the outside of the wall, so the
    # opening takes a plug's moulded grip, up to 14 by 8.8 mm.
    tray = tray.cut(box(-1, w + 0.01, W / 2 - 7.0, W / 2 + 7.0, top - 2.6, top + 6.2))
    # Ethernet: a slot the socket drops into, open above, as wide as the first design's,
    # which the socket went into. The lid closes it down to 4 mm over the socket.
    tray = tray.cut(box(L - w - 0.01, L + 1, by + RJ45_Y - 0.3, by + RJ45_Y + RJ45_WIDE + 0.3,
                        zb + 0.7, case.rim_z + 1))
    # Wires leave through a notch in one wall, under the lid.
    tray = tray.cut(box(36.0, 48.0, W - w - 0.01, W + 1, case.lid_z - 5.0, case.rim_z + 1))
    # Air.
    tray = vents(tray, case, [14.0 + 6.0 * n for n in range(6)], 12.0, 19.0, near=True)

    # What keeps it down: a spring bar across each socket.
    bars = [Bar(case, bx + 3.2, top + USB_C_TALL, 1.35),
            Bar(case, bx + 54.0, top + RJ45_TALL, 1.35)]
    for bar in bars:
        tray = bar.slots(tray)

    def part(x0, x1, y0, y1, z0, z1):
        return box(bx + x0, bx + x1, by + y0, by + y1, top + z0, top + z1)

    middle = WIDTH / 2
    board = [
        ("board", box(bx, bx + LENGTH, by, by + WIDTH, zb, top), GREEN),
        ("usb-c", part(-USB_C_OUT, 5.7, middle - 4.48, middle + 4.48, 0, USB_C_TALL), STEEL),
        ("ethernet", part(RJ45_X, LENGTH + RJ45_OUT, RJ45_Y, RJ45_Y + RJ45_WIDE, 0, RJ45_TALL), STEEL),
        ("poe header", part(39.6, 42.1, middle - 7.6, middle + 7.6, 0, 8.5), YELLOW),
        ("chip", part(23.5, 30.5, middle - 3.5, middle + 3.5, 0, 0.9), BLACK),
        ("ethernet chip", box(bx + 22.0, bx + 30.0, by + 6.5, by + 14.5, zb - 0.9, zb), BLACK),
        ("socket pins", box(bx + 43.5, bx + 52.0, by + 4.0, by + 17.0, zb - 1.8, zb), STEEL),
    ]
    notes = [
        "Lower the board straight in, the Ethernet socket into its slot.",
        "Push a bar through each pair of slots, from either side. Press its leading end down as it comes off the socket, so that it finds the slot in the other wall, and push until it clicks in flush.",
        "A bar bows up about half a millimetre over its socket. A board up to 1.6 mm thick still fits under it.",
        "To take a bar out, push its end with a small screwdriver from the other side.",
        "Solder wires to the pads, not pin headers: there is no room under the board for pins.",
        "Drawn without the PoE module. With it, measure its height over the board before closing the lid: there is 17 mm.",
        "If the board will not go down between the teeth, scrape them: they are drawn 0.15 mm from each edge.",
    ]
    return Design("rp2350-poe-eth", "Fab-mod V.Ethernet (Waveshare RP2350-POE-ETH)", case, tray,
                  case.lid(), board, notes, bars)
