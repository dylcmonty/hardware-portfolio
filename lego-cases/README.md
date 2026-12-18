# Cases that plug into LEGO®-compatible bricks

Three cases, each a tray and a lid. Outside, each is a brick: a whole number of studs long
and wide, a whole number of plates tall, studs on the lid and sockets under the tray. They
stack on a baseplate, on bricks and on each other.

![Raspberry Pi 4 Model B](images/pi4b-case.jpg)

| Case | Studs | Height | Outside, mm | Print time (0.20 mm PLA) | Filament |
|---|---|---|---|---|---|
| Raspberry Pi 4 Model B | 12 × 8 | 9 plates (3 bricks) | 95.8 × 63.8 × 28.8 | tray 3 h 28 min, lid 2 h 23 min | 49 g |
| Waveshare RP2350-USB-A | 5 × 3 | 6 plates (2 bricks) | 39.8 × 23.8 × 19.2 | tray 50 min, lid 27 min | 9 g |
| Waveshare RP2350-POE-ETH | 9 × 4 | 8 plates | 71.8 × 31.8 × 25.6 | tray 1 h 53 min, lid 56 min | 22 g |
| Coupon: a 2 × 4 brick, to try the fit | 4 × 2 | 2 plates | 31.8 × 15.8 × 6.4 | 23 min | 3 g |

![Waveshare RP2350-USB-A](images/rp2350-usb-a-case.jpg)

![Waveshare RP2350-POE-ETH](images/rp2350-poe-eth-case.jpg)

## How a case is built

- **Tray.** A floor one plate thick with the sockets under it, 2 mm walls, and the
  openings for that board's connectors.
- **Lid.** A flat slab: a plug that drops inside the walls and a flange that covers them,
  so every stud stands on the lid. The plug's sides lean out at 45 degrees into a matching
  seat on the walls. A ridge along each long side snaps into a groove.
- **No supports, no screws for the lid.** Both parts print as they are modelled: the tray
  with its sockets on the bed, the lid with its plug on the bed and its studs up.

## The files

| File | What it is |
|---|---|
| `lego.py` | Studs, sockets, a plain brick, and the tray and lid of a case before anything is cut for a board |
| `cases.py` | The three cases and the coupon. Every number says where it comes from: the maker's drawing, or an estimate |
| `build.py` | Builds the parts as STL and STEP and checks them |
| `render.py` | Draws the pictures on this page |
| `plate.py` | Lays several parts out on one plate, to print them as one job |

`build.py` stops with an error if a board's stand-in cuts into its tray or lid, if the lid
cuts into the tray, if a part is not one solid, or if a case is not the size its studs say.

## What is tried and what is not

| | |
|---|---|
| Checked by the build | Sizes, that each part is one solid, that no board cuts into its case |
| Sliced | Every part, for a Creality Ender-3, with no supports |
| Not yet tried | How hard a printed stud grips a real brick, and how hard each lid snaps in. The coupon is printed first to set that |
| Estimated | Connector overhangs and heights that the makers' drawings do not give. `cases.py` marks each one |

Board dimensions are from the makers' drawings: Raspberry Pi's mechanical drawing for the
Pi 4 Model B, and Waveshare's outline drawings for the two RP2350 boards.

LEGO® is a trademark of the LEGO Group, which does not sponsor, authorise or endorse
these designs.
