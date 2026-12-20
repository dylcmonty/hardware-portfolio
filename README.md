# Hardware design work

Circuit boards drawn in KiCad, and printed parts written as code, by Fruitful Network
Development LLC. Each folder holds the design files themselves, so they can be opened,
checked and rebuilt.

| Project | What it is | State |
|---|---|---|
| [`control-deck/`](control-deck/) | A 44-key keyboard: a two-layer board, a printed tray and printed keycaps | Tray and keycaps printed |
| [`lego-cases/`](lego-cases/) | Cases for four boards and a junction module that plug into LEGO®-compatible bricks | One printed; four drawn and checked, prints under way |
| [`fab-mod/`](fab-mod/) | Two carrier boards for an RP2350 module, one for a USB machine and one for Ethernet | Revision A drafts: pass KiCad's checks, not fabricated |
| [`modules/`](modules/) | A scanner arm and an energy monitor in use, with their wiring, and the junction module's wiring map | Scanner arm and Ener-mod built; the junction's wiring at revision B, not verified |

![The keyboard's board](control-deck/images/control-deck-pcb.png)

![The scanner arm over its turntable](modules/images/scanner-arm-in-use.jpg)

![A case for the Raspberry Pi 4 Model B](lego-cases/images/pi4b-case.jpg)

![A carrier board for the RP2350-USB-A](fab-mod/fab-mod.v-usb-micro/PCB/images/angled.png)

## How the work is done

- **Boards** are drawn in KiCad and pass its electrical and design rule checks before
  anything is exported for a manufacturer.
- **Printed parts** are Python programs (CadQuery). A dimension is a number in a file, so
  a part is changed by changing the number and building again.
- **Every design says what is measured and what is assumed.** A part that has not been
  printed, or a board that has not been made, is marked as such.

© Fruitful Network Development LLC. Shown for review; please ask before reusing a design.
