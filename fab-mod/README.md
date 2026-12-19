# Fab-mod carrier boards, revision A

Two small carrier boards, one for each version of the Fab-mod. Each takes a Waveshare
RP2350 module and adds the same "fixed side" beside it: the JCOM connector toward the
Uni-mod, protection on the 5 V and UART lines, two LEDs and two mounting holes.

**Revision A is a draft for showing and review. Nothing has been fabricated, the modules
are not in hand, and the boards are not released for fabrication.** Several decisions
these boards depend on are still open; the tables below say which.

A Fab-mod is the small module that sits between one workshop machine (a 3D printer, a CNC
mill) and a wired network of such modules. Toward the network every Fab-mod is the same:
5 V, ground and a UART on one four-pin connector, called JCOM here. Toward the machine it
differs: V.USB is a USB host for a printer's serial port, V.Ethernet speaks Ethernet. The
junction it plugs into is called the Uni-mod.

| | V.USB | V.Ethernet |
|---|---|---|
| Folder | `fab-mod.v-usb-micro/PCB/` | `fab-mod.v-ethernet/PCB/` |
| Module | Waveshare RP2350-USB-A, 33.00 x 17.50 mm | Waveshare RP2350-POE-ETH, 63.00 x 21.00 mm |
| Carrier size | 33.0 x 32.5 mm | 63.0 x 33.0 mm |
| How the module mounts | Soldered flat by its 18 castellated pads | On two 1x16 pin headers, 2.54 mm pitch |
| Board | 2 layers, 1.6 mm, ground pour on both sides | The same |
| Parts beside the module | 15, the same on both boards | |

| V.USB | V.Ethernet |
|---|---|
| ![V.USB carrier, angled view](fab-mod.v-usb-micro/PCB/images/angled.png) | ![V.Ethernet carrier, angled view](fab-mod.v-ethernet/PCB/images/angled.png) |
| ![V.USB carrier, top](fab-mod.v-usb-micro/PCB/images/top.png) | ![V.Ethernet carrier, top](fab-mod.v-ethernet/PCB/images/top.png) |

The module shapes in the pictures are plain stand-in blocks, drawn to the modules' outline
sizes. They are not models of the real parts.

## The circuit

The fixed side is the same on both boards, part for part and place for place. `check.py`
compares the two layouts and fails if they differ.

| Part | Value | What it does |
|---|---|---|
| J1 | JST PH, 4 pins, side entry | JCOM, toward the Uni-mod |
| F1 | Resettable fuse, 0.75 A hold, 1206 | In series with the incoming 5 V |
| D1 | SMF5.0A, 5 V TVS | Clamps the 5 V rail to ground, after the fuse |
| C1, C2 | 22 µF 0805, 100 nF 0603 | Bulk and bypass on the 5 V rail |
| D4, D5 | PESD3V3L1BA, SOD-323 | ESD diode to ground on each UART line, at the connector |
| R1, R2 | 220 Ω 0603 | In series with each UART line, between the diode and the module |
| R3, D2 | 1 kΩ, green LED 0603 | PWR: lit while the module's 3.3 V is up |
| R4, D3 | 1 kΩ, yellow LED 0603 | STA: driven by GP2, for firmware to use |
| H1, H2 | 2.7 mm holes | For M2.5 screws |

JCOM:

| Pin | Net | Direction | Goes to |
|---:|---|---|---|
| 1 | `+5V_IN` | Uni-mod to Fab-mod | F1, then the 5 V rail |
| 2 | `GND` | | Ground |
| 3 | `UNI_TX` | Uni-mod to Fab-mod | D4, R2, then the module's UART0 RX (GP1) |
| 4 | `UNI_RX` | Fab-mod to Uni-mod | D5, R1, from the module's UART0 TX (GP0) |

Module pads used. Every other pad carries a no-connect mark.

| Net | RP2350-USB-A pad | RP2350-POE-ETH pin |
|---|---|---|
| `+5V` | 5V (the module's VSYS) | 31, VSYS |
| `+3V3` | 3V3 | 28, 3V3(OUT) |
| `GND` | GND | 3, 8, 13, 20, 25, 30 |
| `UART0_TX` | GP0 | 1, GP0 |
| `UART0_RX` | GP1 | 2, GP1 |
| `STATUS` | GP2 | 4, GP2 |

## Decided, assumed, unverified

| Item | State | Note |
|---|---|---|
| The fixed side is the same on every version | Decided | It is the rule that defines the module |
| JCOM carries 5 V, ground, UART TX and UART RX | Decided | |
| The carrier is the module's length and no longer | Decided | The USB and Ethernet plugs go on the short ends |
| JCOM's pin order and its JST PH connector | Proposal | The Uni-mod's end of this cable is not defined yet |
| UART0 on GP0 and GP1, STATUS on GP2 | Assumed | Free on both modules as far as the pinout pictures show |
| Part values and part numbers | Assumed | Suggestions. Not checked for stock, price or a second source |
| The castellation lands on V.USB: 1.6 x 3.33 mm, reaching 1.2 mm past the module's edge | Assumed | My own shape. No land pattern from Waveshare was found |
| The design rules: 0.2 mm clearance, 0.25 mm tracks, 0.6 / 0.3 mm vias | Assumed | Chosen to sit inside a standard two-layer service. Not checked against a maker's current rules page |
| RP2350-USB-A pad names | Settled | Waveshare's pinout picture and its schematic agree |
| RP2350-USB-A underside | Unverified | A photo shows no parts, but the USB shells' legs come through. Whether they stand proud is not known. The carrier keeps its top copper out from under the module |
| How far the USB-A socket overhangs the module's end | Unverified | The drawing read does not give it |
| RP2350-POE-ETH pin names | Settled | Places from Waveshare's labelled picture, which is a bottom view, mirrored. Numbers and names checked against Waveshare's schematic on 2026-12-19: they agree. The schematic calls pin 25 GND; the symbol here says AGND, on the same net |
| VSYS (pin 31) is the right 5 V input on the POE-ETH | Settled | Waveshare's schematic, 2026-12-19: pin 31 is VSYS, and the USB-C socket's VBUS reaches it through a Schottky diode. 5 V from JCOM does not reach the USB-C socket |
| Which pins the W6300 Ethernet chip uses | Unverified | GP16 to GP21 are not on the pads. GP15 and GP22 are left unused in case they are shared |
| What the POE-ETH does to VSYS when it is powered over Ethernet | Settled, decision open | Waveshare's schematic, 2026-12-19: the PoE header's 5 V reaches VSYS through a second diode. Powered over Ethernet, the module would put about 5 V out on JCOM through F1. The QIDI Q2 gives no power on its port, so it does not arise there. What to do about it waits on the network's power question |
| Room under the POE-ETH on its headers | Unverified | A header's 2.54 mm body is assumed to clear the parts under the module |

## Where this differs from the first plan

| Planned | Built | Why |
|---|---|---|
| A strip of about 10 mm along one long side | 12.0 mm | The side-entry JST is 8.7 mm deep. At 10 mm the protection parts do not fit beside it on the 33 mm board |
| Both modules soldered flat | V.Ethernet stands on pin headers | The RP2350-POE-ETH has the W6300, a flash chip, a crystal and the socket's pins on its underside |
| Carrier wider on one side only | V.USB also has 3.0 mm beyond the far pads | Three signals leave the far row through vias there and cross under the module on the bottom layer |
| An ESD part near J1 | Two single diodes, not one array | They fit in the row between the connector and the module |

## Checks, 2026-12-17

Run with KiCad 10.0.9. `check.py` exits with status 0 only if all of them pass.

| Check | V.USB | V.Ethernet |
|---|---|---|
| 1. Electrical rules (`kicad-cli sch erc`, all severities) | 0 errors, 0 warnings | 0 errors, 0 warnings |
| 2. Design rules, zones refilled (`kicad-cli pcb drc`, all severities, with schematic parity) | 0 errors, 6 warnings, 0 unconnected, 0 parity issues | 0 errors, 6 warnings, 0 unconnected, 0 parity issues |
| 3. Board nets against the schematic's netlist, by script | 23 nets, 46 pins, 16 parts: equal | 32 nets, 60 pins, 16 parts: equal |
| 4. Module pads against the drawing, by script | 18 pads, first at 2.880 mm, pitch 2.54 mm, castellation lines 15.24 mm apart and inside the lands, lands reach 1.20 mm past the edge, board length 33.00 mm | 32 pads, first at 1.350 mm, pitch 2.54 mm, rows 17.780 mm apart, board length 63.00 mm |
| 5. Exports | Written | Written |
| 6. The fixed side is placed the same on both boards | 15 parts: equal | |

The six warnings on each board are all "silkscreen clipped by board edge", and all are
J1's outline. The connector's face is flush with the board's edge on purpose, so the plug
clears it; the outline there will be cut off.

Checks 3 and 4 were also run against a wrong board and wrong drawing numbers, and failed
as they should. What these checks do not show: that the pad names are right, that the
parts are the right choice, or that a real module fits. Those wait for the modules.

## Reference sheets

Each version has a seven-page reference sheet: the module diagram, the schematic, a pin
diagram for each part, the interfaces, a dimensioned top view, the parts and sources with
their dates, and how sure each statement is.

- [`fab-mod.v-usb-micro/fab-mod.v-usb-micro.pdf`](fab-mod.v-usb-micro/fab-mod.v-usb-micro.pdf)
- [`fab-mod.v-ethernet/fab-mod.v-ethernet.pdf`](fab-mod.v-ethernet/fab-mod.v-ethernet.pdf)

They are drawn from data, not by hand. The program that draws them refuses a sheet that
disagrees with its KiCad schematic on any part, value or pin, so a sheet cannot quietly
fall behind its board.

## For the reviewer

- **Back-feed.** There is no diode in the 5 V path. On the RP2350-USB-A the 5V pad is
  VSYS, joined directly to VBUS of both USB sockets. A computer on its USB-C socket and
  the Uni-mod on JCOM would be joined at 5 V, and F1 also carries whatever the USB-A
  device draws.
- **No reverse-polarity protection** on JCOM beyond the connector's key.
- **`UNI_TX` has no pull-up.** With the cable unplugged the module's RX floats unless the
  firmware turns on the pin's own pull-up.
- **Tight spots.** On V.USB the nearest pad in the strip is about 0.5 mm from the ends of
  the castellation lands: solder the module first, or use hot air. On V.Ethernet the 5 V
  track is 0.5 mm wide where it passes between two header pads, with 0.22 mm on each
  side.
- **Mounting.** Both holes are in the strip, 27 mm apart. On the 63 mm V.Ethernet board
  the Ethernet end is unsupported. A third hole at that end is a candidate for
  revision B.
- **LED current** is about 1 mA with 1 kΩ at 3.3 V. Change R3 and R4 to taste.

## Files

| File | What it is |
|---|---|
| `build.py` | Generates everything below from the tables at its top. Runs in the KiCad flatpak's Python |
| `check.py` | The checks and the exports. Runs on the laptop's Python 3.10 |
| `sexpr.py` | A small reader and writer for KiCad's file format, used by both |
| `lib/fabmod.kicad_sym` | Symbols for the two modules |
| `lib/fabmod.pretty/` | Footprints for the two modules |
| `lib/fabmod.3dshapes/` | The stand-in shapes for the pictures |
| `fab-mod.v-usb-micro/PCB/`, `fab-mod.v-ethernet/PCB/` | Each board's project, schematic, board, library tables and `images/` |

Generated files are in git so the boards can be opened without building. Change the
design in `build.py`, not in KiCad: a rebuild overwrites the schematic and the board.

## Rebuild

```sh
flatpak run --command=python3 org.kicad.KiCad build.py
python3 check.py
```

The schematic PDF, Gerbers, drill files, position file, parts list and the check reports
go to `out/<board>/`, which is not in git. The pictures go to `<board>/images/`.
`check.py --no-render` skips the pictures.

KiCad gives tracks, zones and footprints new ids on every build, so the two `.kicad_pcb`
files and the two footprints differ after a rebuild even when the design does not. The
schematics, project files and symbols come out the same each time.

To open a board by hand, open `fab-mod.v-usb-micro/PCB/fab-mod-v-usb.kicad_pro` or
`fab-mod.v-ethernet/PCB/fab-mod-v-ethernet.kicad_pro` in KiCad 10.

## Sources

Read 2026-12-17:

- Waveshare RP2350-USB-A: the product page (`https://www.waveshare.com/rp2350-usb-a.htm`)
  and wiki (`https://www.waveshare.com/wiki/RP2350-USB-A`): dimension drawing, labelled
  pinout picture, top and underside photos, and the schematic PDF.
- Waveshare RP2350-POE-ETH: the product page (`https://www.waveshare.com/rp2350-poe-eth.htm`)
  and wiki (`https://www.waveshare.com/wiki/RP2350-POE-ETH`): dimension drawing and
  labelled pinout picture. Its schematic was found later and read on 2026-12-19.
