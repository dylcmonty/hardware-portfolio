#!/usr/bin/env python3
"""Generate the two Fab-mod carrier boards, revision A.

Run with the Python inside the KiCad 10 flatpak, from anywhere under the home folder:

    flatpak run --command=python3 org.kicad.KiCad build.py

It writes the project-local library (`lib/`), and for each board a schematic, a board and a
project file (`fab-mod.v-usb-micro/PCB/`, `fab-mod.v-ethernet/PCB/`). Everything is derived from the tables in this file,
so the design is changed here and rebuilt, not edited by hand. `check.py` then runs the
checks and the exports.

Revision A is a draft for review. Nothing here is released for fabrication.
"""

import json
import os
import subprocess
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import sexpr  # noqa: E402
from sexpr import Q  # noqa: E402

REVISION = "A"
DATE = "2026-12-17"
DRAFT_NOTE = "Draft for review. Not released for fabrication."

STOCK = "/app/extensions/Library"
LIB_DIR = os.path.join(HERE, "lib")
PRETTY = os.path.join(LIB_DIR, "fabmod.pretty")
SHAPES = os.path.join(LIB_DIR, "fabmod.3dshapes")
SYMBOLS = os.path.join(LIB_DIR, "fabmod.kicad_sym")

NAMESPACE = uuid.UUID("6f0f2c5e-2f3b-4c58-9c5e-fab0d0000a01")


def uid(*key):
    """The same id for the same key on every build, so a rebuild changes no ids."""
    return str(uuid.uuid5(NAMESPACE, "/".join(str(part) for part in key)))


# ---------------------------------------------------------------------------------------
# The modules, from Waveshare's drawings and pinout pictures (see README.md for sources).
# Lengths in millimetres. `x` runs from the USB-C end along the module.
# ---------------------------------------------------------------------------------------

USB_A = {
    "symbol": "RP2350-USB-A",
    "footprint": "RP2350-USB-A_Castellated",
    "length": 33.00,
    "width": 17.50,
    "pitch": 2.54,
    "first": 2.88,          # first pad centre from the USB-C end
    "per_side": 9,
    "inset": 1.13,          # castellation centres in from each long edge
    # Pad numbers follow header P1 of Waveshare's schematic; names are the silkscreen's.
    # Far side from the USB-C end, then the strip side from the USB-C end.
    "far": [("1", "GP0"), ("2", "GP1"), ("3", "GP2"), ("4", "GP3"), ("5", "GP4"),
            ("6", "GP5"), ("7", "GP6"), ("8", "GP7"), ("9", "GP8")],
    "near": [("18", "5V"), ("17", "GND"), ("16", "3V3"), ("15", "GP29"), ("14", "GP28"),
             ("13", "GP27"), ("12", "GP26"), ("11", "GP10"), ("10", "GP9")],
    "datasheet": "https://www.waveshare.com/wiki/RP2350-USB-A",
    "description": "Waveshare RP2350-USB-A, soldered flat by its castellated pads",
}

POE_ETH = {
    "symbol": "RP2350-POE-ETH",
    "footprint": "RP2350-POE-ETH_Headers",
    "length": 63.00,
    "width": 21.00,
    "pitch": 2.54,
    "first": 1.35,
    "per_side": 16,
    "inset": 1.61,          # (21.00 - 17.78) / 2
    "near": [("1", "GP0"), ("2", "GP1"), ("3", "GND"), ("4", "GP2"), ("5", "GP3"),
             ("6", "GP4"), ("7", "GP5"), ("8", "GND"), ("9", "GP6"), ("10", "GP7"),
             ("11", "GP8"), ("12", "GP9"), ("13", "GND"), ("14", "GP10"), ("15", "GP11"),
             ("16", "GP12")],
    "far": [("32", "VBUS"), ("31", "VSYS"), ("30", "GND"), ("29", "3V3_EN"),
            ("28", "3V3"), ("27", "ADC_VREF"), ("26", "GP28"), ("25", "AGND"),
            ("24", "GP27"), ("23", "GP26"), ("22", "RUN"), ("21", "GP22"), ("20", "GND"),
            ("19", "GP15"), ("18", "GP14"), ("17", "GP13")],
    "datasheet": "https://www.waveshare.com/wiki/RP2350-POE-ETH",
    "description": "Waveshare RP2350-POE-ETH on two 1x16 2.54 mm pin headers",
}

LAND_OUT = 1.20    # a castellation land reaches this far beyond the module's edge
LAND_IN = 1.00     # and this far inward of the castellation centres
LAND_W = 1.60
HEADER_PAD = 1.60
HEADER_DRILL = 1.00

PIN_TYPES = {"5V": "power_in", "VSYS": "power_in", "GND": "power_in", "AGND": "power_in",
             "3V3": "power_out", "VBUS": "passive", "ADC_VREF": "passive",
             "3V3_EN": "input", "RUN": "input"}

# ---------------------------------------------------------------------------------------
# The fixed side: the same parts in the same places on both boards.
# `x` is from the USB-C end; `v` is across the strip, from the module's edge outward.
# ---------------------------------------------------------------------------------------

STRIP = 12.0

KINDS = {
    # kind: (symbol, footprint library, footprint, schematic rotation)
    "jcom": ("Connector_Generic:Conn_01x04", "Connector_JST", "JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal"),
    "fuse": ("Device:Polyfuse", "Fuse", "Fuse_1206_3216Metric"),
    "tvs": ("Device:D_Zener", "Diode_SMD", "D_SMF"),
    "esd": ("Device:D_TVS", "Diode_SMD", "D_SOD-323"),
    "c0805": ("Device:C", "Capacitor_SMD", "C_0805_2012Metric"),
    "c0603": ("Device:C", "Capacitor_SMD", "C_0603_1608Metric"),
    "r0603": ("Device:R", "Resistor_SMD", "R_0603_1608Metric"),
    "led": ("Device:LED", "LED_SMD", "LED_0603_1608Metric"),
    "hole": ("Mechanical:MountingHole", "MountingHole", "MountingHole_2.7mm_M2.5"),
}

# ref, kind, value, x, v, board rotation, {pad: net}, silkscreen reference shown
PARTS = [
    ("J1", "jcom", "JCOM", 17.2, 5.75, 0, {"1": "+5V_IN", "2": "GND", "3": "UNI_TX", "4": "UNI_RX"}, False),
    ("F1", "fuse", "PTC 0.75A", 15.8, 2.6, 180, {"1": "+5V_IN", "2": "+5V"}, False),
    ("D1", "tvs", "SMF5.0A", 3.0, 2.6, 180, {"1": "+5V", "2": "GND"}, False),
    ("C1", "c0805", "22u", 8.0, 7.0, 270, {"1": "+5V", "2": "GND"}, False),
    ("C2", "c0603", "100n", 10.6, 6.6, 270, {"1": "+5V", "2": "GND"}, False),
    ("D2", "led", "PWR green", 11.9, 2.6, 180, {"1": "GND", "2": "LED_PWR"}, False),
    ("D3", "led", "STA yellow", 30.9, 4.9, 180, {"1": "GND", "2": "LED_STA"}, False),
    ("D4", "esd", "PESD3V3L1BA", 19.9, 2.6, 180, {"1": "UNI_TX", "2": "GND"}, False),
    ("D5", "esd", "PESD3V3L1BA", 29.8, 2.6, 0, {"1": "UNI_RX", "2": "GND"}, False),
    ("R1", "r0603", "220R", 26.5, 2.6, 180, {"1": "UNI_RX", "2": "UART0_TX"}, False),
    ("R2", "r0603", "220R", 23.3, 2.6, 0, {"1": "UNI_TX", "2": "UART0_RX"}, False),
    ("R3", "r0603", "1k", 8.785, 2.6, 0, {"1": "+3V3", "2": "LED_PWR"}, False),
    ("R4", "r0603", "1k", 27.5, 4.9, 0, {"1": "STATUS", "2": "LED_STA"}, False),
    ("H1", "hole", "M2.5", 3.0, 8.8, 0, {}, False),
    ("H2", "hole", "M2.5", 30.0, 8.8, 0, {}, False),
]

POWER_NETS = ("GND", "+5V", "+3V3")


def net_name(net):
    """A power symbol names its net bare; a local label names it with a leading slash."""
    return net if net in POWER_NETS or net.startswith("unconnected-") else "/" + net


def open_pin(ref, label, number):
    """KiCad's name for the net of a pin that carries a no-connect mark."""
    return "unconnected-(%s-%s-Pad%s)" % (ref, label, number)


BOARDS = {
    "v-usb": {
        "folder": os.path.join("fab-mod.v-usb-micro", "PCB"),
        "file": "fab-mod-v-usb",
        "title": "Fab-mod V.USB carrier",
        "short": "FAB-MOD V.USB",
        "module": USB_A,
        "far_margin": 3.0,     # room beyond the far lands for the vias to the bottom layer
        "notes": ["Soldered flat by its castellated pads.",
                  "Its 5V pad is the module's VSYS: joined to VBUS of both USB sockets, no diode.",
                  "UART0 is GP0 (TX) and GP1 (RX). STATUS is GP2."],
        "module_nets": {"18": "+5V", "17": "GND", "16": "+3V3",
                        "1": "UART0_TX", "2": "UART0_RX", "3": "STATUS"},
    },
    "v-ethernet": {
        "folder": os.path.join("fab-mod.v-ethernet", "PCB"),
        "file": "fab-mod-v-ethernet",
        "title": "Fab-mod V.Ethernet carrier",
        "short": "FAB-MOD V.ETHERNET",
        "module": POE_ETH,
        "far_margin": 0.0,
        "notes": ["On two 1x16 pin headers: the module has parts underneath.",
                  "VSYS (pin 31) is taken as the 5 V input. Not verified: no schematic found.",
                  "UART0 is GP0 (TX) and GP1 (RX). STATUS is GP2. GP15 and GP22 are left alone."],
        "module_nets": {"31": "+5V", "28": "+3V3", "1": "UART0_TX", "2": "UART0_RX",
                        "4": "STATUS", "3": "GND", "8": "GND", "13": "GND", "20": "GND",
                        "25": "GND", "30": "GND"},
    },
}

# Where the board sits on the drawing sheet: the corner at the USB-C end, far side.
OX, OY = 100.0, 80.0


def board_size(board):
    module = board["module"]
    return module["length"], board["far_margin"] + module["width"] + STRIP


def strip_y(board):
    return board["far_margin"] + board["module"]["width"]


# ---------------------------------------------------------------------------------------
# Symbols
# ---------------------------------------------------------------------------------------

def font(size=1.27):
    return ["effects", ["font", ["size", size, size]]]


def prop(name, value, x, y, angle=0, hide=False, justify=None, size=1.27):
    node = ["property", Q(name), Q(value), ["at", x, y, angle]]
    if hide:
        node.append(["hide", "yes"])
    effects = font(size)
    if justify:
        effects.append(["justify"] + list(justify))
    node.append(effects)
    return node


def module_symbol(module):
    """A plain box: the strip-side pads on the left, the far-side pads on the right."""
    name = module["symbol"]
    rows = module["per_side"]
    half = (rows - 1) * 2.54 / 2
    top = half + 3.81
    pins = []
    for side, x, angle in (("near", -15.24, 0), ("far", 15.24, 180)):
        for row, (number, label) in enumerate(module[side]):
            kind = PIN_TYPES.get(label, "bidirectional")
            pins.append(["pin", kind, "line", ["at", x, half - row * 2.54, angle], ["length", 2.54],
                         ["name", Q(label), font()], ["number", Q(number), font()]])
    return ["symbol", Q(name),
            ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"], ["in_pos_files", "yes"],
            ["duplicate_pin_numbers_are_jumpers", "no"],
            prop("Reference", "U", -12.7, top + 3.81, justify=("left",)),
            prop("Value", name, -12.7, top + 1.27, justify=("left",)),
            prop("Footprint", "fabmod:" + module["footprint"], 0, 0, hide=True),
            prop("Datasheet", module["datasheet"], 0, 0, hide=True),
            prop("Description", module["description"], 0, 0, hide=True),
            ["symbol", Q(name + "_0_1"),
             ["rectangle", ["start", -12.7, top], ["end", 12.7, -top],
              ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]],
            ["symbol", Q(name + "_1_1")] + pins,
            ["embedded_fonts", "no"]]


_stock_text = {}


def stock_symbol(lib_id):
    """A symbol from KiCad's own library, as it must appear in a schematic's `lib_symbols`."""
    lib, name = lib_id.split(":")
    if lib not in _stock_text:
        with open(os.path.join(STOCK, "symbols", lib + ".kicad_sym"), encoding="utf-8") as handle:
            _stock_text[lib] = handle.read()
    chunk = sexpr.cut(_stock_text[lib], '(symbol "%s"\n' % name)
    if chunk is None:
        raise SystemExit("symbol %s is not in KiCad's library" % lib_id)
    node = sexpr.parse(chunk)
    if sexpr.find(node, "extends"):
        raise SystemExit("symbol %s is derived; pick its base symbol" % lib_id)
    node[1] = Q(lib_id)
    return node


def symbol_pins(node):
    """{number: (x, y, angle, name)} for unit 1, body style 1 of a library symbol."""
    pins = {}
    for unit in sexpr.find_all(node, "symbol"):
        for pin in sexpr.find_all(unit, "pin"):
            at = sexpr.find(pin, "at")
            pins[str(sexpr.find(pin, "number")[1])] = (
                float(at[1]), float(at[2]), int(float(at[3])), str(sexpr.find(pin, "name")[1]))
    return pins


def write_symbol_library():
    lib = ["kicad_symbol_lib", ["version", 20251024], ["generator", Q("fabmod_build")],
           ["generator_version", Q("10.0")], module_symbol(USB_A), module_symbol(POE_ETH)]
    with open(SYMBOLS, "w", encoding="utf-8") as handle:
        handle.write(sexpr.dump(lib) + "\n")
    # Let KiCad rewrite the library in its own current format; this also proves it reads it.
    subprocess.run(["kicad-cli", "sym", "upgrade", "--force", SYMBOLS], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------------------------------
# Schematic
# ---------------------------------------------------------------------------------------

G = 1.27   # the schematic grid


class Sheet:
    """Collects a schematic's items. Positions are in millimetres on the sheet."""

    def __init__(self, board_key, board):
        self.key = board_key
        self.board = board
        self.root = uid(board_key, "sheet")
        self.items = []
        self.lib = {}
        self.power_count = 0
        self.flag_count = 0
        self.symbol_ids = {}

    # -- geometry -----------------------------------------------------------------------
    @staticmethod
    def turn(x, y, rotation, mirror):
        """A library offset (y up) as an offset on the sheet (y down)."""
        if mirror == "y":
            x = -x
        vx, vy = x, -y
        if rotation == 0:
            return vx, vy
        if rotation == 90:
            return vy, -vx
        if rotation == 180:
            return -vx, -vy
        if rotation == 270:
            return -vy, vx
        raise ValueError(rotation)

    def library(self, lib_id):
        if lib_id not in self.lib:
            if lib_id.startswith("fabmod:"):
                module = USB_A if lib_id.endswith(USB_A["symbol"]) else POE_ETH
                node = module_symbol(module)
                node[1] = Q(lib_id)
            else:
                node = stock_symbol(lib_id)
            self.lib[lib_id] = node
        return self.lib[lib_id]

    # -- items --------------------------------------------------------------------------
    def wire(self, x1, y1, x2, y2):
        self.items.append(["wire", ["pts", ["xy", x1, y1], ["xy", x2, y2]],
                           ["stroke", ["width", 0], ["type", "default"]],
                           ["uuid", Q(uid(self.key, "wire", x1, y1, x2, y2))]])

    def label(self, text, x, y, dx, dy):
        angle = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(dx, dy)]
        side = "left" if angle in (0, 90) else "right"
        self.items.append(["label", Q(text), ["at", x, y, angle],
                           ["effects", ["font", ["size", 1.27, 1.27]], ["justify", side, "bottom"]],
                           ["uuid", Q(uid(self.key, "label", text, x, y))]])

    def no_connect(self, x, y):
        self.items.append(["no_connect", ["at", x, y], ["uuid", Q(uid(self.key, "nc", x, y))]])

    def text(self, text, x, y, size=1.27):
        self.items.append(["text", Q(text), ["exclude_from_sim", "no"], ["at", x, y, 0],
                           ["effects", ["font", ["size", size, size]], ["justify", "left", "bottom"]],
                           ["uuid", Q(uid(self.key, "text", text, x, y))]])

    def symbol(self, lib_id, ref, value, footprint, x, y, rotation=0, mirror=None, hidden_ref=False,
               on_board=True, in_bom=True, fields=None, ref_at=None, value_at=None, description=""):
        node = self.library(lib_id)
        ident = uid(self.key, "symbol", ref)
        self.symbol_ids[ref] = ident
        upright = 90 if rotation in (90, 270) else 0
        ref_at = ref_at or (x + 2.54, y - 1.27)
        value_at = value_at or (x + 2.54, y + 1.27)
        item = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, rotation]]
        if mirror:
            item.append(["mirror", mirror])
        item += [["unit", 1], ["body_style", 1], ["exclude_from_sim", "no"],
                 ["in_bom", "yes" if in_bom else "no"], ["on_board", "yes" if on_board else "no"],
                 ["dnp", "no"], ["uuid", Q(ident)],
                 prop("Reference", ref, ref_at[0], ref_at[1], upright, hide=hidden_ref),
                 prop("Value", value, value_at[0], value_at[1], upright),
                 prop("Footprint", footprint, x, y, hide=True),
                 prop("Datasheet", "", x, y, hide=True),
                 prop("Description", description, x, y, hide=True)]
        for name, text in (fields or {}).items():
            item.append(prop(name, text, x, y, hide=True))
        pins = symbol_pins(node)
        for number in pins:
            item.append(["pin", Q(number), ["uuid", Q(uid(self.key, "pin", ref, number))]])
        item.append(["instances", ["project", Q(self.board["file"]),
                                   ["path", Q("/" + self.root), ["reference", Q(ref)], ["unit", 1]]]])
        self.items.append(item)
        ends = {}
        for number, (px, py, angle, _name) in pins.items():
            ox, oy = self.turn(px, py, rotation, mirror)
            # A pin's line runs from its end toward the body; the wire leaves the other way.
            out = {0: (-1, 0), 90: (0, -1), 180: (1, 0), 270: (0, 1)}[angle]
            dx, dy = self.turn(out[0], out[1], rotation, mirror)
            ends[number] = (round(x + ox, 4), round(y + oy, 4), int(round(dx)), int(round(dy)))
        return ends

    def junction(self, x, y):
        self.items.append(["junction", ["at", x, y], ["diameter", 0], ["color", 0, 0, 0, 0],
                           ["uuid", Q(uid(self.key, "junction", x, y))]])

    def path(self, *points):
        """Wire segments through the points, one segment per pair, so every node is a wire end."""
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            self.wire(x1, y1, x2, y2)

    def power(self, net, x, y, side=None):
        """A power symbol with its pin at (x, y); `side` turns it to point left or right."""
        self.power_count += 1
        ref = "#PWR%02d" % self.power_count
        down = net == "GND"
        if side is None:
            rotation, value_at = 0, (x, y + 3.81 if down else y - 3.81)
        else:
            sign = -1 if side == "left" else 1
            rotation = {("left", True): 270, ("right", True): 90, ("left", False): 90, ("right", False): 270}[(side, down)]
            value_at = (x + sign * (4.2 + 0.55 * len(net)), y)
        self.symbol("power:" + net, ref, net, "", x, y, rotation=rotation, hidden_ref=True,
                    ref_at=(x, y + 7.62), value_at=value_at)

    def flag(self, x, y):
        self.flag_count += 1
        self.symbol("power:PWR_FLAG", "#FLG%02d" % self.flag_count, "PWR_FLAG", "", x, y,
                    hidden_ref=True, ref_at=(x, y - 7.62), value_at=(x, y - 5.08))

    def connect(self, end, net, stub=5.08):
        """Tie one pin of the module to a net: a short wire, then a power symbol or a label."""
        x, y, dx, dy = end
        if net is None:
            self.no_connect(x, y)
            return
        ex, ey = round(x + dx * stub, 4), round(y + dy * stub, 4)
        self.wire(x, y, ex, ey)
        if net in POWER_NETS:
            self.power(net, ex, ey, side=("left" if dx < 0 else "right") if dx else None)
        else:
            self.label(net, ex, ey, dx, dy)

    def dump(self):
        board = self.board
        head = ["kicad_sch", ["version", 20250901], ["generator", Q("fabmod_build")],
                ["generator_version", Q("10.0")], ["uuid", Q(self.root)], ["paper", Q("A4")],
                ["title_block", ["title", Q(board["title"])], ["date", Q(DATE)], ["rev", Q(REVISION)],
                 ["company", Q("FabLab")], ["comment", 1, Q(DRAFT_NOTE)],
                 ["comment", 2, Q("Generated by projects/fab-mod/build.py")]],
                ["lib_symbols"] + [self.lib[key] for key in sorted(self.lib)]]
        tail = [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]], ["embedded_fonts", "no"]]
        return sexpr.dump(head + self.items + tail) + "\n"


def part_fields(kind):
    return {
        "fuse": {"Note": "1206 resettable fuse, 0.75 A hold, rated 6 V or more"},
        "tvs": {"Note": "5 V stand-off TVS, one direction, DO-219AB (SMF)"},
        "esd": {"Note": "3.3 V two-direction ESD diode, SOD-323"},
        "jcom": {"Note": "JST PH 4-pin side entry, S4B-PH-K-S"},
    }.get(kind, {})


def write_schematic(key, board, path):
    sheet = Sheet(key, board)
    module = board["module"]
    parts = {part[0]: part for part in PARTS}

    def half(text):
        return 0.55 * len(text)

    def place(ref, x, y, rotation=0, mirror=None, fields="beside"):
        """Put a part on the sheet and return where its pins end: {number: (x, y)}."""
        _ref, kind, value, _x, _v, _rot, _nets, _silk = parts[ref]
        lib_id, fp_lib, fp_name = KINDS[kind]
        if fields == "beside":     # a part drawn upright: its name and value to the right
            where = {"ref_at": (x + 2.9 + half(ref), y - 1.27), "value_at": (x + 2.9 + half(value), y + 1.27)}
        elif fields == "around":   # a part drawn lying down: its name above, its value below
            where = {"ref_at": (x, y - 3.81), "value_at": (x, y + 3.81)}
        else:
            where = fields
        ends = sheet.symbol(lib_id, ref, value, fp_lib + ":" + fp_name, x, y, rotation, mirror,
                            fields=part_fields(kind), in_bom=(kind != "hole"), **where)
        return {number: end[:2] for number, end in ends.items()}

    sheet.text(board["title"] + ", revision " + REVISION, 20.32, 20.32, 2.54)
    sheet.text(DRAFT_NOTE + " The module is not in hand.", 20.32, 25.4)

    # JCOM and the 5 V entry.
    sheet.text("JCOM and the 5 V entry", 20.32, 38.1, 1.778)
    sheet.text("JCOM is the fixed side, toward the Uni-mod. UNI_TX is Uni-mod to Fab-mod, UNI_RX is Fab-mod to Uni-mod.",
               20.32, 41.91)
    j1 = place("J1", 30.48, 55.88, mirror="y", fields={"ref_at": (29.21, 49.53), "value_at": (29.21, 64.77)})
    f1 = place("F1", 58.42, 53.34, rotation=90, fields={"ref_at": (58.42, 49.53), "value_at": (58.42, 57.15)})
    d1 = place("D1", 73.66, 60.96, rotation=270)
    c1 = place("C1", 91.44, 60.96)
    c2 = place("C2", 104.14, 60.96)
    top, low = 53.34, 68.58
    sheet.path(j1["1"], f1["1"])
    sheet.label("+5V_IN", 40.64, top, 1, 0)
    sheet.path(f1["2"], (73.66, top), (91.44, top), (104.14, top), (116.84, top), (127.0, top))
    sheet.path((73.66, low), (91.44, low), (104.14, low), (116.84, low), (127.0, low))
    for part in (d1, c1, c2):
        sheet.path((part["1"][0], top), part["1"])
        sheet.path(part["2"], (part["2"][0], low))
    for x in (73.66, 91.44, 104.14, 116.84):
        sheet.junction(x, top)
    for x in (91.44, 104.14, 116.84):
        sheet.junction(x, low)
    sheet.power("+5V", 127.0, top)
    sheet.flag(116.84, top)
    sheet.power("GND", 127.0, low)
    sheet.flag(116.84, low)
    sheet.path(j1["2"], (48.26, j1["2"][1]), (48.26, 63.5))
    sheet.power("GND", 48.26, 63.5)
    for number, net in (("3", "UNI_TX"), ("4", "UNI_RX")):
        x, y = j1[number]
        sheet.path((x, y), (x + 2.54, y))
        sheet.label(net, x + 2.54, y, 1, 0)

    # UART.
    sheet.text("UART protection", 20.32, 88.9, 1.778)
    sheet.text("An ESD diode at the connector, then 220 ohm in series.", 20.32, 92.71)
    for y, diode, resistor, line, pin in ((101.6, "D4", "R2", "UNI_TX", "UART0_RX"),
                                          (129.54, "D5", "R1", "UNI_RX", "UART0_TX")):
        d = place(diode, 38.1, y + 7.62, rotation=270)
        r = place(resistor, 55.88, y, rotation=90, fields="around")
        sheet.path((25.4, y), (38.1, y), r["1"])
        sheet.path((38.1, y), d["1"])
        sheet.junction(38.1, y)
        sheet.label(line, 25.4, y, 1, 0)
        sheet.path(r["2"], (63.5, y))
        sheet.label(pin, 63.5, y, 1, 0)
        sheet.power("GND", *d["2"])

    # Indicators.
    sheet.text("Indicators", 96.52, 88.9, 1.778)
    sheet.text("PWR lights while the module's 3.3 V is up. STA is GP2, driven by firmware.", 96.52, 92.71)
    r3 = place("R3", 111.76, 101.6, rotation=90, fields="around")
    d2 = place("D2", 134.62, 101.6, rotation=180, fields={"ref_at": (134.62, 96.52), "value_at": (134.62, 105.41)})
    sheet.path((101.6, 101.6), r3["1"])
    sheet.power("+3V3", 101.6, 101.6)
    sheet.path(r3["2"], d2["2"])
    sheet.label("LED_PWR", 118.11, 101.6, 1, 0)
    sheet.path(d2["1"], (144.78, 101.6), (144.78, 105.41))
    sheet.power("GND", 144.78, 105.41)
    r4 = place("R4", 111.76, 129.54, rotation=90, fields="around")
    d3 = place("D3", 134.62, 129.54, rotation=180, fields={"ref_at": (134.62, 124.46), "value_at": (134.62, 133.35)})
    sheet.path((97.79, 129.54), r4["1"])
    sheet.label("STATUS", 97.79, 129.54, 1, 0)
    sheet.path(r4["2"], d3["2"])
    sheet.label("LED_STA", 118.11, 129.54, 1, 0)
    sheet.path(d3["1"], (144.78, 129.54), (144.78, 133.35))
    sheet.power("GND", 144.78, 133.35)

    # The module.
    sheet.text("Module", 187.96, 38.1, 1.778)
    for row, line in enumerate(board["notes"]):
        sheet.text(line, 187.96, 41.91 + 3.81 * row)
    rows = module["per_side"]
    span = (rows - 1) * 1.27 + 3.81
    centre_y = 63.5 + span
    ends = sheet.symbol("fabmod:" + module["symbol"], "U1", module["symbol"],
                        "fabmod:" + module["footprint"], 228.6, centre_y,
                        ref_at=(228.6, centre_y - span - 3.81), value_at=(228.6, centre_y - span - 1.27),
                        description=module["description"])
    for number, end in ends.items():
        net = board["module_nets"].get(number)
        # Power symbols sit close to the pin and labels further out, so neither covers the other.
        sheet.connect(end, net, stub=2.54 if net in POWER_NETS else 15.24)

    # Mounting holes.
    sheet.text("Mounting holes, M2.5", 96.52, 152.4, 1.778)
    place("H1", 104.14, 162.56)
    place("H2", 127.0, 162.56)

    with open(path, "w", encoding="utf-8") as handle:
        handle.write(sheet.dump())
    return sheet


# ---------------------------------------------------------------------------------------
# Footprints and stand-in 3D shapes for the two modules
# ---------------------------------------------------------------------------------------

def write_shape(path, boxes):
    """A VRML file of coloured boxes. Each box: (x0, x1, y0, y1, z0, z1, (r, g, b)).

    x and y are footprint millimetres (y down); KiCad reads a VRML unit as 2.54 mm.
    """
    lines = ["#VRML V2.0 utf8", "# Stand-in shape for the renders. Not a model of the real part."]
    for x0, x1, y0, y1, z0, z1, colour in boxes:
        cx, cy, cz = (x0 + x1) / 2, -(y0 + y1) / 2, (z0 + z1) / 2
        lines.append(
            "Transform { translation %.4f %.4f %.4f children [ Shape { appearance Appearance { "
            "material Material { diffuseColor %.2f %.2f %.2f specularColor 0.2 0.2 0.2 shininess 0.3 } } "
            "geometry Box { size %.4f %.4f %.4f } } ] }"
            % (cx / 2.54, cy / 2.54, cz / 2.54, colour[0], colour[1], colour[2],
               (x1 - x0) / 2.54, (y1 - y0) / 2.54, (z1 - z0) / 2.54))
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


BLUE, STEEL, BLACK, GOLD = (0.05, 0.16, 0.45), (0.58, 0.59, 0.61), (0.08, 0.08, 0.09), (0.83, 0.68, 0.21)


def pad_x(module, index):
    return -module["length"] / 2 + module["first"] + index * module["pitch"]


def write_module_footprints():
    import pcbnew

    def mm(value):
        return pcbnew.FromMM(value)

    def vec(x, y):
        return pcbnew.VECTOR2I(mm(x), mm(y))

    def shape(fp, layer, kind, x0, y0, x1, y1, width):
        item = pcbnew.PCB_SHAPE(fp)
        item.SetShape(kind)
        item.SetStart(vec(x0, y0))
        item.SetEnd(vec(x1, y1))
        item.SetLayer(layer)
        item.SetWidth(mm(width))
        fp.Add(item)

    def text(fp, layer, string, x, y, size, thickness):
        item = pcbnew.PCB_TEXT(fp)
        item.SetText(string)
        item.SetLayer(layer)
        item.SetPosition(vec(x, y))
        item.SetTextSize(vec(size, size))
        item.SetTextThickness(mm(thickness))
        fp.Add(item)

    def start(module, attributes, mounting):
        fp = pcbnew.FOOTPRINT(None)
        fp.SetFPID(pcbnew.LIB_ID("fabmod", module["footprint"]))
        fp.SetLibDescription("%s. %s Revision %s draft: pad names from Waveshare's pinout picture, "
                             "sizes from its dimension drawing; not checked against a real module."
                             % (module["description"], mounting, REVISION))
        fp.SetKeywords("Waveshare RP2350 module Fab-mod")
        fp.SetAttributes(attributes)
        half_l, half_w = module["length"] / 2, module["width"] / 2
        fp.Reference().SetText("REF**")
        fp.Reference().SetLayer(pcbnew.F_SilkS)
        fp.Reference().SetPosition(vec(0, -2.0))
        fp.Reference().SetTextSize(vec(1.0, 1.0))
        fp.Reference().SetTextThickness(mm(0.15))
        fp.Value().SetText(module["footprint"])
        fp.Value().SetLayer(pcbnew.F_Fab)
        fp.Value().SetPosition(vec(0, 2.0))
        fp.Value().SetTextSize(vec(1.0, 1.0))
        fp.Value().SetTextThickness(mm(0.15))
        shape(fp, pcbnew.F_Fab, pcbnew.SHAPE_T_RECT, -half_l, -half_w, half_l, half_w, 0.1)
        text(fp, pcbnew.F_SilkS, module["symbol"], 0, 0, 1.0, 0.15)
        text(fp, pcbnew.F_SilkS, "USB-C", -half_l + 3.2, 0, 0.8, 0.12)
        model = pcbnew.FP_3DMODEL()
        model.m_Filename = "${KIPRJMOD}/../../lib/fabmod.3dshapes/%s.wrl" % module["symbol"]
        fp.Models().push_back(model)
        return fp, half_l, half_w

    # RP2350-USB-A: castellation lands.
    module = USB_A
    fp, half_l, half_w = start(module, pcbnew.FP_SMD, "Lands for soldering the module flat.")
    land_len = LAND_OUT + module["inset"] + LAND_IN
    land_mid = half_w + LAND_OUT - land_len / 2
    for side, sign in (("far", -1), ("near", 1)):
        for index, (number, label) in enumerate(module[side]):
            pad = pcbnew.PAD(fp)
            pad.SetNumber(number)
            pad.SetPinFunction(label)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            pad.SetLayerSet(pcbnew.PAD.SMDMask())
            pad.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
            pad.SetRoundRectRadiusRatio(0.2)
            pad.SetSize(vec(LAND_W, land_len))
            pad.SetPosition(vec(pad_x(module, index), sign * land_mid))
            fp.Add(pad)
    shape(fp, pcbnew.F_Fab, pcbnew.SHAPE_T_RECT, -half_l - 0.8, -4.47, -half_l + 6.55, 4.47, 0.1)   # USB-C
    shape(fp, pcbnew.F_Fab, pcbnew.SHAPE_T_RECT, half_l - 9.6, -6.55, half_l, 6.55, 0.1)            # USB-A
    text(fp, pcbnew.F_SilkS, "USB-A", half_l - 4.0, 0, 0.8, 0.12)
    reach = half_w + LAND_OUT + 0.2
    shape(fp, pcbnew.F_CrtYd, pcbnew.SHAPE_T_RECT, -half_l - 0.25, -reach, half_l + 0.25, reach, 0.05)
    # Silkscreen: the body's edge where no land crosses it, as a placement guide.
    last = pad_x(module, module["per_side"] - 1) + LAND_W / 2 + 0.6
    for sign in (-1, 1):
        shape(fp, pcbnew.F_SilkS, pcbnew.SHAPE_T_SEGMENT, last, sign * half_w, half_l - 0.6, sign * half_w, 0.12)
    os.makedirs(PRETTY, exist_ok=True)
    target = os.path.join(PRETTY, module["footprint"] + ".kicad_mod")
    if os.path.exists(target):
        os.remove(target)
    pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintSave(PRETTY, fp)

    boxes = [(-half_l, half_l, -half_w, half_w, 0.02, 1.02, BLUE),
             (-half_l - 0.8, -half_l + 6.55, -4.47, 4.47, 1.02, 4.22, STEEL),
             (half_l - 9.6, half_l + 1.2, -6.55, 6.55, 1.02, 7.82, STEEL),
             (-5.0, 2.0, -3.5, 3.5, 1.02, 1.9, BLACK)]
    for index in range(module["per_side"]):
        for sign in (-1, 1):
            edge = sign * half_w
            boxes.append((pad_x(module, index) - 0.75, pad_x(module, index) + 0.75,
                          min(edge, edge - sign * 1.6), max(edge, edge - sign * 1.6), 0.0, 1.06, GOLD))
    os.makedirs(SHAPES, exist_ok=True)
    write_shape(os.path.join(SHAPES, module["symbol"] + ".wrl"), boxes)

    # RP2350-POE-ETH: two rows of header holes.
    module = POE_ETH
    fp, half_l, half_w = start(module, pcbnew.FP_THROUGH_HOLE,
                               "Holes for two 1x16 pin headers; the module stands 2.5 mm off the board.")
    row = half_w - module["inset"]
    for side, sign in (("far", -1), ("near", 1)):
        for index, (number, label) in enumerate(module[side]):
            pad = pcbnew.PAD(fp)
            pad.SetNumber(number)
            pad.SetPinFunction(label)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
            pad.SetLayerSet(pcbnew.PAD.PTHMask())
            pad.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT if number == "1" else pcbnew.PAD_SHAPE_CIRCLE)
            if number == "1":
                pad.SetRoundRectRadiusRatio(0.15)
            pad.SetSize(vec(HEADER_PAD, HEADER_PAD))
            pad.SetDrillSize(vec(HEADER_DRILL, HEADER_DRILL))
            pad.SetPosition(vec(pad_x(module, index), sign * row))
            fp.Add(pad)
    jack_start = -half_l + (65.88 - 21.3)
    shape(fp, pcbnew.F_Fab, pcbnew.SHAPE_T_RECT, -half_l - 0.8, -4.475, -half_l + 6.55, 4.475, 0.1)      # USB-C
    shape(fp, pcbnew.F_Fab, pcbnew.SHAPE_T_RECT, jack_start, -8.05, half_l + 2.88, 7.95, 0.1)            # RJ45
    text(fp, pcbnew.F_SilkS, "RJ45", half_l - 8.0, 0, 0.8, 0.12)
    shape(fp, pcbnew.F_CrtYd, pcbnew.SHAPE_T_RECT, -half_l - 0.25, -half_w - 0.25, half_l + 2.88 + 0.25, half_w + 0.25, 0.05)
    shape(fp, pcbnew.F_SilkS, pcbnew.SHAPE_T_SEGMENT, -half_l + 0.6, half_w, half_l - 0.6, half_w, 0.12)
    target = os.path.join(PRETTY, module["footprint"] + ".kicad_mod")
    if os.path.exists(target):
        os.remove(target)
    pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintSave(PRETTY, fp)

    lift = 2.54   # the plastic of a pin header
    first, last_x = pad_x(module, 0) - 1.27, pad_x(module, module["per_side"] - 1) + 1.27
    boxes = [(first, last_x, -row - 1.27, -row + 1.27, 0.0, lift, BLACK),
             (first, last_x, row - 1.27, row + 1.27, 0.0, lift, BLACK),
             (-half_l, half_l, -half_w, half_w, lift, lift + 1.6, BLUE),
             (-half_l - 0.8, -half_l + 6.55, -4.475, 4.475, lift + 1.6, lift + 4.8, STEEL),
             (jack_start, half_l + 2.88, -8.05, 7.95, lift + 1.6, lift + 15.0, STEEL),
             (-half_l + 21.5, -half_l + 28.5, -3.5, 3.5, lift + 1.6, lift + 2.5, BLACK)]
    for index in range(module["per_side"]):
        for sign in (-1, 1):
            boxes.append((pad_x(module, index) - 0.32, pad_x(module, index) + 0.32,
                          sign * row - 0.32, sign * row + 0.32, -3.0, lift + 2.2, GOLD))
    write_shape(os.path.join(SHAPES, module["symbol"] + ".wrl"), boxes)


# ---------------------------------------------------------------------------------------
# Project files
# ---------------------------------------------------------------------------------------

STOCK_SYMBOL_LIBS = ("Connector_Generic", "Device", "Mechanical", "power")
STOCK_FOOTPRINT_LIBS = ("Capacitor_SMD", "Connector_JST", "Diode_SMD", "Fuse", "LED_SMD", "MountingHole", "Resistor_SMD")

RULES = {
    "min_clearance": 0.2,
    "min_track_width": 0.25,
    "min_via_diameter": 0.6,
    "min_via_annular_width": 0.13,
    "min_through_hole_diameter": 0.3,
    "min_hole_clearance": 0.25,
    "min_hole_to_hole": 0.25,
    "min_copper_edge_clearance": 0.3,
    "min_silk_clearance": 0.0,
    "min_text_height": 0.8,
    "min_text_thickness": 0.08,
}

NET_CLASSES = [
    {"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3},
    {"name": "Power", "clearance": 0.2, "track_width": 0.5, "via_diameter": 0.6, "via_drill": 0.3, "priority": 0},
]
POWER_PATTERNS = ("GND", "+5V", "+3V3", "/+5V_IN")


def write_tables(folder):
    rows = ['  (lib (name "fabmod")(type "KiCad")(uri "${KIPRJMOD}/../../lib/fabmod.kicad_sym")(options "")(descr "The two modules"))']
    for lib in STOCK_SYMBOL_LIBS:
        rows.append('  (lib (name "%s")(type "KiCad")(uri "${KICAD10_SYMBOL_DIR}/%s.kicad_sym")(options "")(descr ""))' % (lib, lib))
    with open(os.path.join(folder, "sym-lib-table"), "w", encoding="utf-8") as handle:
        handle.write("(sym_lib_table\n  (version 7)\n" + "\n".join(rows) + "\n)\n")
    rows = ['  (lib (name "fabmod")(type "KiCad")(uri "${KIPRJMOD}/../../lib/fabmod.pretty")(options "")(descr "The two modules"))']
    for lib in STOCK_FOOTPRINT_LIBS:
        rows.append('  (lib (name "%s")(type "KiCad")(uri "${KICAD10_FOOTPRINT_DIR}/%s.pretty")(options "")(descr ""))' % (lib, lib))
    with open(os.path.join(folder, "fp-lib-table"), "w", encoding="utf-8") as handle:
        handle.write("(fp_lib_table\n  (version 7)\n" + "\n".join(rows) + "\n)\n")


def patch_project(path):
    """Put this design's rules and net classes into the project file KiCad wrote."""
    with open(path, encoding="utf-8") as handle:
        project = json.load(handle)
    settings = project.setdefault("board", {}).setdefault("design_settings", {})
    settings.setdefault("rules", {}).update(RULES)
    settings["track_widths"] = [0.0, 0.25, 0.4, 0.5, 0.8]
    settings["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}]
    nets = project.setdefault("net_settings", {})
    classes = nets.get("classes") or [{}]
    template = dict(classes[0])
    nets["classes"] = [dict(template, **entry) for entry in NET_CLASSES]
    nets["netclass_patterns"] = [{"netclass": "Power", "pattern": pattern} for pattern in POWER_PATTERNS]
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(project, handle, indent=2, sort_keys=True)
        handle.write("\n")


# ---------------------------------------------------------------------------------------
# Board
# ---------------------------------------------------------------------------------------

class Layout:
    """One board being drawn. Positions are millimetres from the board's corner."""

    def __init__(self, key, board, symbol_ids):
        import pcbnew
        self.pcbnew = pcbnew
        self.key = key
        self.spec = board
        self.symbol_ids = symbol_ids
        self.length, self.height = board_size(board)
        self.y0 = strip_y(board)
        self.board = pcbnew.BOARD()
        self.nets = {}
        self.footprints = {}
        settings = self.board.GetDesignSettings()
        settings.m_MinClearance = self.mm(RULES["min_clearance"])
        settings.m_TrackMinWidth = self.mm(RULES["min_track_width"])
        settings.m_ViasMinSize = self.mm(RULES["min_via_diameter"])
        settings.m_MinThroughDrill = self.mm(RULES["min_through_hole_diameter"])
        settings.m_CopperEdgeClearance = self.mm(RULES["min_copper_edge_clearance"])
        settings.m_HoleClearance = self.mm(RULES["min_hole_clearance"])
        settings.m_HoleToHoleMin = self.mm(RULES["min_hole_to_hole"])
        settings.m_TentViasFront = True
        settings.m_TentViasBack = True
        block = self.board.GetTitleBlock()
        block.SetTitle(board["title"])
        block.SetRevision(REVISION)
        block.SetDate(DATE)
        block.SetCompany("FabLab")
        block.SetComment(0, DRAFT_NOTE)
        block.SetComment(1, "Generated by projects/fab-mod/build.py")

    # -- units and points ---------------------------------------------------------------
    def mm(self, value):
        return self.pcbnew.FromMM(value)

    def at(self, x, y):
        return self.pcbnew.VECTOR2I(self.mm(OX + x), self.mm(OY + y))

    def s(self, x, v):
        """A point in the strip: x from the USB-C end, v outward from the module's edge."""
        return (x, self.y0 + v)

    def net(self, name):
        full = net_name(name)
        if full not in self.nets:
            item = self.pcbnew.NETINFO_ITEM(self.board, full)
            self.board.Add(item)
            self.nets[full] = item
        return self.nets[full]

    def pad(self, ref, number):
        for pad in self.footprints[ref].Pads():
            if pad.GetNumber() == number:
                pos = pad.GetPosition()
                return (self.pcbnew.ToMM(pos.x) - OX, self.pcbnew.ToMM(pos.y) - OY)
        raise KeyError((ref, number))

    # -- things on the board ------------------------------------------------------------
    def place(self, ref, library, name, value, x, y, rotation, nets, silk_ref=True, fields=None,
              pin_names=None, description=None):
        pcbnew = self.pcbnew
        if library == "fabmod":
            fp = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintLoad(PRETTY, name)
        else:
            fp = pcbnew.FootprintLoad(os.path.join(STOCK, "footprints", library + ".pretty"), name)
        if fp is None:
            raise SystemExit("footprint %s:%s not found" % (library, name))
        fp.SetFPID(pcbnew.LIB_ID(library, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPosition(self.at(x, y))
        fp.SetOrientationDegrees(rotation)
        fp.SetPath(pcbnew.KIID_PATH("/" + self.symbol_ids[ref]))
        fp.SetSheetname("/")
        fp.SetSheetfile(self.spec["file"] + ".kicad_sch")
        if not silk_ref:
            fp.Reference().SetVisible(False)
        if description is not None:
            fp.SetField("Description", description)
        for field_name, text in (fields or {}).items():
            field = pcbnew.PCB_FIELD(fp, pcbnew.FIELD_T_USER, field_name)
            field.SetText(text)
            field.SetVisible(False)
            field.SetLayer(pcbnew.F_Fab)
            field.SetPosition(self.at(x, y))
            fp.Add(field)
        self.board.Add(fp)
        for pad in fp.Pads():
            number = pad.GetNumber()
            if not number:
                continue
            label = (pin_names or {}).get(number)
            if label:
                pad.SetPinFunction(label)
            wanted = nets.get(number)
            if wanted is None and label:
                wanted = open_pin(ref, label, number)
            if wanted:
                pad.SetNet(self.net(wanted))
        self.footprints[ref] = fp
        return fp

    def track(self, net, width, layer, *points):
        pcbnew = self.pcbnew
        resolved = []
        for point in points:
            if isinstance(point, tuple) and len(point) == 2 and isinstance(point[0], str):
                point = self.pad(*point)
            resolved.append(point)
        for start, end in zip(resolved, resolved[1:]):
            if abs(start[0] - end[0]) < 1e-6 and abs(start[1] - end[1]) < 1e-6:
                continue
            item = pcbnew.PCB_TRACK(self.board)
            item.SetStart(self.at(*start))
            item.SetEnd(self.at(*end))
            item.SetWidth(self.mm(width))
            item.SetLayer(pcbnew.F_Cu if layer == "F" else pcbnew.B_Cu)
            item.SetNet(self.net(net))
            self.board.Add(item)

    def via(self, net, point, diameter=0.6, drill=0.3):
        pcbnew = self.pcbnew
        item = pcbnew.PCB_VIA(self.board)
        item.SetViaType(pcbnew.VIATYPE_THROUGH)
        item.SetPosition(self.at(*point))
        item.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        item.SetWidth(pcbnew.F_Cu, self.mm(diameter))
        item.SetDrill(self.mm(drill))
        item.SetNet(self.net(net))
        self.board.Add(item)
        return point

    def text(self, string, x, y, size=0.8, layer="F", justify="center", thickness=None):
        pcbnew = self.pcbnew
        item = pcbnew.PCB_TEXT(self.board)
        item.SetText(string)
        item.SetLayer(pcbnew.F_SilkS if layer == "F" else pcbnew.B_SilkS)
        item.SetPosition(self.at(x, y))
        item.SetTextSize(pcbnew.VECTOR2I(self.mm(size), self.mm(size)))
        item.SetTextThickness(self.mm(thickness or max(0.12, size * 0.15)))
        item.SetHorizJustify({"center": pcbnew.GR_TEXT_H_ALIGN_CENTER, "left": pcbnew.GR_TEXT_H_ALIGN_LEFT,
                              "right": pcbnew.GR_TEXT_H_ALIGN_RIGHT}[justify])
        if layer == "B":
            item.SetMirrored(True)
        self.board.Add(item)

    def outline(self, radius=1.0):
        pcbnew = self.pcbnew
        length, height = self.length, self.height
        corners = [(radius, 0, length - radius, 0), (length, radius, length, height - radius),
                   (length - radius, height, radius, height), (0, height - radius, 0, radius)]
        for x1, y1, x2, y2 in corners:
            item = pcbnew.PCB_SHAPE(self.board)
            item.SetShape(pcbnew.SHAPE_T_SEGMENT)
            item.SetStart(self.at(x1, y1))
            item.SetEnd(self.at(x2, y2))
            item.SetLayer(pcbnew.Edge_Cuts)
            item.SetWidth(self.mm(0.1))
            self.board.Add(item)
        k = radius * (1 - 0.70710678)
        arcs = [((0, radius), (k, k), (radius, 0)),
                ((length - radius, 0), (length - k, k), (length, radius)),
                ((length, height - radius), (length - k, height - k), (length - radius, height)),
                ((radius, height), (k, height - k), (0, height - radius))]
        for start, mid, end in arcs:
            item = pcbnew.PCB_SHAPE(self.board)
            item.SetShape(pcbnew.SHAPE_T_ARC)
            item.SetArcGeometry(self.at(*start), self.at(*mid), self.at(*end))
            item.SetLayer(pcbnew.Edge_Cuts)
            item.SetWidth(self.mm(0.1))
            self.board.Add(item)

    def zone(self, layer, corners, net=None, name="", keepout=False):
        pcbnew = self.pcbnew
        item = pcbnew.ZONE(self.board)
        item.SetLayer(pcbnew.F_Cu if layer == "F" else pcbnew.B_Cu)
        item.SetZoneName(name)
        chain = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in corners:
            chain.Append(self.mm(OX + x), self.mm(OY + y))
        chain.SetClosed(True)
        item.AddPolygon(chain)
        if keepout:
            item.SetIsRuleArea(True)
            item.SetDoNotAllowZoneFills(True)
            item.SetDoNotAllowTracks(True)
            item.SetDoNotAllowVias(True)
            item.SetDoNotAllowPads(False)
            item.SetDoNotAllowFootprints(False)
        else:
            item.SetNet(self.net(net))
            item.SetLocalClearance(self.mm(0.25))
            item.SetMinThickness(self.mm(0.25))
            item.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
            item.SetThermalReliefGap(self.mm(0.3))
            item.SetThermalReliefSpokeWidth(self.mm(0.4))
            item.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        self.board.Add(item)
        return item


def draw_board(key, board, symbol_ids, path):
    import pcbnew
    lay = Layout(key, board, symbol_ids)
    module = board["module"]
    length, height = lay.length, lay.height
    s = lay.s
    lay.outline()

    # The module.
    mid_y = board["far_margin"] + module["width"] / 2
    lay.place("U1", "fabmod", module["footprint"], module["symbol"], length / 2, mid_y, 0,
              board["module_nets"], silk_ref=False, pin_names=dict(module["near"] + module["far"]),
              description=module["description"])
    # The fixed side.
    for ref, kind, value, x, v, rotation, nets, silk in PARTS:
        _symbol, library, name = KINDS[kind]
        lay.place(ref, library, name, value, x, lay.y0 + v, rotation, nets, silk_ref=silk, fields=part_fields(kind))

    F, B = "F", "B"
    sig, pwr, gnd = 0.25, 0.8, 0.4

    # --- top layer, the same on both boards ---
    lay.track("+5V_IN", pwr, F, ("J1", "1"), ("F1", "1"))
    rail = 4.95
    lay.track("+5V", pwr, F, ("F1", "2"), s(14.4, rail), s(4.45, rail), ("D1", "1"))
    lay.track("+5V", pwr, F, s(8.0, rail), ("C1", "1"))
    lay.track("+5V", pwr, F, s(10.6, rail), ("C2", "1"))
    lay.track("UNI_TX", sig, F, ("J1", "3"), s(21.2, 3.4), s(20.95, 3.15), ("D4", "1"))
    lay.track("UNI_TX", sig, F, s(21.2, 3.4), s(22.0, 2.6), ("R2", "1"))
    lay.track("UNI_RX", sig, F, ("J1", "4"), s(23.2, 4.75), s(24.2, 3.75), s(27.325, 3.75), ("R1", "1"))
    lay.track("UNI_RX", sig, F, ("R1", "1"), ("D5", "1"))
    lay.track("UART0_RX", sig, F, ("R2", "2"), s(24.125, 2.3), s(24.9, 1.525), lay.via("UART0_RX", s(24.9, 1.0)))
    lay.track("UART0_TX", sig, F, ("R1", "2"), s(25.675, 2.325), lay.via("UART0_TX", s(26.5, 1.5)))
    lay.track("STATUS", sig, F, ("R4", "1"), lay.via("STATUS", s(25.9, 4.9)))
    lay.track("LED_STA", sig, F, ("R4", "2"), ("D3", "2"))
    lay.track("LED_PWR", sig, F, ("R3", "2"), ("D2", "2"))
    lay.track("GND", gnd, F, ("D4", "2"), s(18.85, 3.6), s(19.2, 3.95), ("J1", "2"))
    lay.track("GND", gnd, F, ("D2", "1"), lay.via("GND", s(12.6875, 3.5)))
    lay.track("GND", gnd, F, ("D1", "2"), lay.via("GND", s(1.55, 4.0)))
    lay.track("GND", gnd, F, ("D5", "2"), lay.via("GND", s(32.0, 3.75)))
    lay.track("GND", gnd, F, ("D3", "1"), s(32.0, 4.5875), s(32.0, 3.75))
    lay.track("GND", gnd, F, ("C1", "2"), lay.via("GND", s(6.5, 7.95)))
    lay.track("GND", gnd, F, ("C2", "2"), lay.via("GND", s(11.9, 7.375)))
    for point in (s(6.5, 2.6), s(13.6, 10.6), s(26.4, 11.0), s(1.0, 11.2)):
        lay.via("GND", point)

    # --- bottom layer: three lines run along the strip toward the USB-C end ---
    status_v, rx_v, tx_v = -0.1, 0.5, 1.65
    lay.track("STATUS", sig, B, s(25.9, 4.9), s(27.3, 3.5), s(27.3, status_v + 0.5), s(26.8, status_v))
    lay.track("UART0_RX", sig, B, s(24.9, 1.0), s(24.4, rx_v))
    lay.track("UART0_TX", sig, B, s(26.5, 1.5), s(26.35, tx_v))

    if module is USB_A:
        far = board["far_margin"]
        via_y = 0.9
        # Far-side lands GP0, GP1, GP2 go through vias in the far margin to the bottom layer,
        # then down the board's USB-C end as three lines side by side.
        for number, net in (("1", "UART0_TX"), ("2", "UART0_RX"), ("3", "STATUS")):
            x, y = lay.pad("U1", number)
            lay.track(net, sig, F, lay.via(net, (x, via_y)), (x, far - 0.6))
        tx_x, rx_x, st_x = lay.pad("U1", "1")[0], 3.48, 4.08
        lay.track("UART0_TX", sig, B, (tx_x, via_y), (tx_x, lay.y0 + tx_v - 0.5), s(tx_x + 0.5, tx_v), s(26.35, tx_v))
        x2 = lay.pad("U1", "2")[0]
        lay.track("UART0_RX", sig, B, (x2, via_y), (x2, 1.6), (rx_x, 1.6 + (x2 - rx_x)),
                  (rx_x, lay.y0 + rx_v - 0.5), s(rx_x + 0.5, rx_v), s(24.4, rx_v))
        x3 = lay.pad("U1", "3")[0]
        lay.track("STATUS", sig, B, (x3, via_y), (x3, 1.6), (st_x, 1.6 + (x3 - st_x)),
                  (st_x, lay.y0 + status_v - 0.5), s(st_x + 0.5, status_v), s(26.8, status_v))
        # Strip-side lands: 5 V, ground and 3.3 V are met at their outer ends on the top layer.
        lay.track("+5V", pwr, F, ("D1", "1"), s(4.1, 2.0), s(3.0, 0.9))
        lay.track("+3V3", gnd, F, s(7.96, 0.7), ("R3", "1"))
        lay.track("GND", gnd, F, s(5.8, 0.9), s(5.8, 1.9), s(6.5, 2.6))
        # No copper on the top layer under the module: its underside is not verified flat.
        top, bottom = far, far + module["width"]
        lay.zone(F, [(0, top), (length, top), (length, bottom), (0, bottom)], name="under-module", keepout=True)
    else:
        row_near = lay.pad("U1", "1")[1]
        row_far = lay.pad("U1", "32")[1]
        x4 = lay.pad("U1", "4")[0]
        lay.track("STATUS", sig, B, s(26.8, status_v), s(x4 + 0.5, status_v), (x4, lay.y0 + status_v - 0.5), ("U1", "4"))
        x2 = lay.pad("U1", "2")[0]
        lay.track("UART0_RX", sig, B, s(24.4, rx_v), s(x2 + 0.5, rx_v), (x2, lay.y0 + rx_v - 0.5), ("U1", "2"))
        x1 = lay.pad("U1", "1")[0]
        lay.track("UART0_TX", sig, B, s(26.35, tx_v), s(x1 + 0.5, tx_v), (x1, lay.y0 + tx_v - 0.5), ("U1", "1"))
        # 5 V to VSYS and 3.3 V from 3V3(OUT) cross under the module on the top layer,
        # each between two header pins.
        gap = (lay.pad("U1", "2")[0] + lay.pad("U1", "3")[0]) / 2
        x31 = lay.pad("U1", "31")[0]
        lay.track("+5V", 0.5, F, ("U1", "31"), (gap, row_far + (gap - x31)), s(gap, 1.2),
                  s(4.45, 1.2 + (gap - 4.45)), ("D1", "1"))
        gap = (lay.pad("U1", "4")[0] + lay.pad("U1", "5")[0]) / 2
        x28 = lay.pad("U1", "28")[0]
        lay.track("+3V3", gnd, F, ("U1", "28"), (x28, row_near - 2.4 - (x28 - gap)), (gap, row_near - 2.4),
                  s(gap, 1.0), s(gap - 0.3, 1.3), s(8.26, 1.3), s(7.96, 1.6), ("R3", "1"))
        for x in (20.0, 35.0, 50.0):
            lay.via("GND", (x, 10.5))
        for x in (36.0, 44.0, 52.0, 60.0):
            lay.via("GND", s(x, 0.9))

    # --- ground on both layers ---
    box = [(0, 0), (length, 0), (length, height), (0, height)]
    lay.zone(F, box, net="GND", name="GND top")
    lay.zone(B, box, net="GND", name="GND bottom")

    # --- silkscreen ---
    lay.text("PWR", 11.9, lay.y0 + 3.98, 0.8)
    lay.text("STA", 30.3, lay.y0 + 6.35, 0.8)
    lay.text("JCOM", 12.9, lay.y0 + 8.3, 0.8)
    title = "%s  rev %s  draft" % (board["short"], REVISION)
    if module is USB_A:
        lay.text(title, 20.5, 0.9, 0.8)
    else:
        lay.text(board["short"], 48.0, lay.y0 + 2.7, 1.6)
        lay.text("rev %s  %s" % (REVISION, DATE), 48.0, lay.y0 + 5.0, 1.0)
        lay.text("draft, not for fabrication", 48.0, lay.y0 + 6.8, 1.0)
        lay.text("JCOM  1 +5V  2 GND", 48.0, lay.y0 + 8.8, 1.0)
        lay.text("3 UNI_TX  4 UNI_RX", 48.0, lay.y0 + 10.4, 1.0)
    back_y = board["far_margin"] + module["width"] / 2
    lay.text(board["short"], length / 2, back_y - 4.0, 1.5, layer=B)
    lay.text("rev %s  %s" % (REVISION, DATE), length / 2, back_y - 1.6, 1.0, layer=B)
    lay.text("draft, not for fabrication", length / 2, back_y + 0.4, 1.0, layer=B)
    lay.text("JCOM 1 +5V  2 GND", length / 2, back_y + 3.0, 1.0, layer=B)
    lay.text("3 UNI_TX  4 UNI_RX", length / 2, back_y + 4.8, 1.0, layer=B)

    pcbnew.SaveBoard(path, lay.board)
    return lay


def make_project(path):
    """Have KiCad write the project file that belongs to a board, if there is none yet."""
    import pcbnew
    pcbnew.SaveBoard(path, pcbnew.LoadBoard(path))


def fill_and_save(path):
    """Load the board with its project, fill the zones, and save the board alone."""
    import pcbnew
    board = pcbnew.LoadBoard(path)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(path, board, True)


def stage(name, key):
    """One step for one board. Each runs in its own process: KiCad keeps one project open."""
    board = BOARDS[key]
    folder = os.path.join(HERE, board["folder"])
    base = os.path.join(folder, board["file"])
    if name == "draw":
        os.makedirs(os.path.join(folder, "images"), exist_ok=True)
        write_tables(folder)
        sheet = write_schematic(key, board, base + ".kicad_sch")
        draw_board(key, board, sheet.symbol_ids, base + ".kicad_pcb")
    elif name == "project":
        make_project(base + ".kicad_pcb")
        patch_project(base + ".kicad_pro")
    elif name == "fill":
        fill_and_save(base + ".kicad_pcb")
        # Let KiCad rewrite the schematic in its own current format.
        subprocess.run(["kicad-cli", "sch", "upgrade", "--force", base + ".kicad_sch"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("%-11s %s  %.1f x %.1f mm" % (key, os.path.relpath(base, HERE), *board_size(board)))
    else:
        raise SystemExit("unknown stage %r" % name)


def main():
    if len(sys.argv) == 3:
        stage(sys.argv[1], sys.argv[2])
        return
    os.makedirs(LIB_DIR, exist_ok=True)
    write_symbol_library()
    write_module_footprints()
    for key in BOARDS:
        for name in ("draw", "project", "fill"):
            subprocess.run([sys.executable, os.path.abspath(__file__), name, key], check=True)


if __name__ == "__main__":
    main()
