# Cases that plug into LEGO®-compatible bricks

Five cases, each a tray and a lid. Outside, each is a brick: a whole number of studs long
and wide, a whole number of plates tall, studs on the lid and sockets under the tray. They
stack on a baseplate, on bricks and on each other.

![Raspberry Pi 4 Model B](images/pi4b-case.jpg)

| Case | Studs | Height | Outside, mm | Print time (0.20 mm PLA) | Filament |
|---|---|---|---|---|---|
| Raspberry Pi 4 Model B | 12 × 8 | 9 plates (3 bricks) | 95.8 × 63.8 × 28.8 | tray 3 h 28 min, lid 2 h 23 min | 49 g |
| Waveshare RP2350-USB-A | 5 × 3 | 7 plates | 39.8 × 23.8 × 22.4 | tray 58 min, lid 27 min | 10 g |
| Waveshare RP2350-POE-ETH | 9 × 4 | 9 plates (3 bricks) | 71.8 × 31.8 × 28.8 | tray 2 h 1 min, lid 56 min | 24 g |
| Waveshare Bus Servo Adapter (A) | 6 × 5 | 10 plates | 47.8 × 39.8 × 32.0 | tray 1 h 51 min, lid 47 min | 22 g |
| Junction module: a gigabit switch board, a WIZnet W5500 board and two HARTING ix Industrial jacks | 9 × 11 | 10 plates | 71.8 × 87.8 × 32.0 | tray 4 h 16 min, lid 2 h 27 min | 56 g |
| Coupon: a 2 × 4 brick, to try the fit | 4 × 2 | 2 plates | 31.8 × 15.8 × 6.4 | 23 min | 3 g |

![Waveshare RP2350-USB-A](images/rp2350-usb-a-case-v2.jpg)

![Waveshare RP2350-POE-ETH](images/rp2350-poe-eth-case-v2.jpg)

![Waveshare Bus Servo Adapter (A)](images/bus-servo-adapter-case.jpg)

![The junction module's case](images/uni-mod-case.jpg)

The junction module's case is built in two storeys. The two ix Industrial jacks snap into
HARTING's own panel cutout in the side walls, low down and back to back; the switch
board stands on posts above them, with room over the jacks for their wires; the W5500
board lies across the back. Cut through the jacks:

![The junction module's case, cut through the two jacks](images/uni-mod-case-section.jpg)

## How a case is built

- **Tray.** A floor one plate thick with the sockets under it, 2 mm walls, and the
  openings for that board's connectors.
- **Lid.** A flat slab: a plug that drops inside the walls and a flange that covers them,
  so every stud stands on the lid. The plug's sides lean out at 45 degrees into a matching
  seat on the walls. A ridge along each long side snaps into a groove.
- **What holds the board.** A board with mounting holes is screwed to standoffs. A board
  with none lies in a pocket of its own outline, and a spring bar is pushed through a slot
  in each long wall, across the top of each connector. The bar is drawn half a millimetre
  lower than the connector, so it bows and presses the board down.
- **No supports, no screws for the lid.** Every part prints as it is modelled: the tray
  with its sockets on the bed, the lid with its plug on the bed and its studs up, a bar on
  its side so that it bends along its layers.

## The files

| File | What it is |
|---|---|
| `lego.py` | Studs, sockets, a plain brick, the tray and lid of a case before anything is cut for a board, and the spring bar |
| `../<module>/lego-chassis/chassis.py` | One case each, beside the rest of what belongs to that board. Every number says where it comes from: the maker's drawing or model, a photograph, or an estimate |
| `build.py` | Finds every `chassis.py`, builds the parts as STL and STEP, and checks them |
| `render.py` | Draws the pictures on this page |
| `plate.py` | Lays several parts out on one plate, to print them as one job |

`build.py` stops with an error if a board's stand-in cuts into its tray or lid, if the lid
or a bar cuts into the tray, if a part is not one solid, or if a case is not the size its
studs say.

## What is tried and what is not

| | |
|---|---|
| Checked by the build | Sizes, that each part is one solid, that no board cuts into its case |
| Sliced | Every part, for a Creality Ender-3, with no supports |
| Printed | The Raspberry Pi case, and a first design of the two RP2350 cases. In those two the board was loose: nothing held it down. They were redrawn with the pocket and the spring bars shown here |
| Not yet printed | The two RP2350 cases as redrawn, the servo adapter's case, and the junction module's case |
| Estimated | Connector overhangs and heights that the makers' drawings do not give, and the thickness of the two RP2350 boards. In the junction module's case, the switch board's hole positions are read off a product photograph, and the heights of its parts are estimates. Each `chassis.py` marks every one |

Board dimensions are from the makers: Raspberry Pi's mechanical drawing for the Pi 4
Model B, Waveshare's outline drawings for the two RP2350 boards, and Waveshare's 3D model
for the servo adapter, HARTING's drawing and 3D model for the ix Industrial jack, and
Adafruit's board file for the W5500 board.

LEGO® is a trademark of the LEGO Group, which does not sponsor, authorise or endorse
these designs.
