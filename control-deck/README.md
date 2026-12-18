# Control-Deck: a 44-key keyboard

One circuit board, a printed tray it sits in, and printed keycaps for Gateron KS-33
low-profile switches.

![The board](images/control-deck-pcb.png)

| Part | Files | Made with |
|---|---|---|
| Board | `pcb/C.kicad_sch`, `pcb/C.kicad_pcb`, `pcb/C.kicad_pro` | KiCad. Two layers; a 4 by 11 key matrix on an Arduino Nano form-factor controller, with a small display |
| Tray | `tray/tray.py`, `tray/C_keyboard_tray.stl` | A Python program that reads the board file and builds the tray around its outline, holes and switches |
| Keycaps | `keycaps/keycap.py`, `keycaps/KS-33_keycap_1u.stl`, and a grid of 43 | A Python program; one cap or a full plate of them |

![The tray](images/control-deck-tray.png)

![A keycap](images/control-deck-keycap.png)

## Printing

Both printed parts were made on a Creality Ender-3 in PLA.

| Part | Layer height | Time |
|---|---|---|
| Tray | 0.24 mm | 5 h 20 min |
| 43 keycaps on one plate | 0.12 mm | 6 h 01 min |

## Known gap

`tray.py` reads a second file with the positions of the board's holes and switches,
exported from the board. That file is not included, so the tray can be printed from its
STL but not rebuilt until the positions are exported again.
