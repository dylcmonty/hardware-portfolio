#!/usr/bin/env python3
"""Check the two Fab-mod carrier boards and write their exports.

Run after `build.py`, from anywhere:

    python3 check.py [output_dir]               checks and exports
    python3 check.py [output_dir] --no-render   skip the pictures

For each board it runs KiCad's electrical and design rule checks, compares the board's
nets with the schematic's netlist, and measures the module's pads against the numbers on
Waveshare's dimension drawing. The drawing's numbers are written out again here on
purpose: they do not come from `build.py`.

It ends with a table and exit status 0 only if every check passed. The reports and the
manufacturing files go to `<output_dir>/<board>/` (given no folder, `out/` beside this
file), which is not in git; the pictures go to `<board>/images/`.
"""

import collections
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE)

import sexpr  # noqa: E402

KICAD = ["flatpak", "run", "--command=kicad-cli", "org.kicad.KiCad"]
MODELS = "KICAD10_3DMODEL_DIR=/app/extensions/Library/3dmodels"

# From Waveshare's dimension drawings (millimetres). `first` is the first pad's centre
# from the USB-C end; `rows` is the distance between the two lines of pad centres.
DRAWINGS = {
    "v-usb": {"folder": os.path.join("fab-mod.v-usb-micro", "PCB"), "file": "fab-mod-v-usb",
              "length": 33.00, "width": 17.50, "per_side": 9,
              "pitch": 2.54, "first": 2.88, "rows": 17.50 - 2 * 1.13, "mount": "castellated"},
    "v-ethernet": {"folder": os.path.join("fab-mod.v-ethernet", "PCB"), "file": "fab-mod-v-ethernet",
                   "length": 63.00, "width": 21.00, "per_side": 16,
                   "pitch": 2.54, "first": 1.35, "rows": 17.78, "mount": "headers"},
}
TOLERANCE = 0.005


def run(arguments, timeout=300):
    return subprocess.run(KICAD + arguments, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          universal_newlines=True, timeout=timeout)


def load(path):
    with open(path, encoding="utf-8") as handle:
        return sexpr.parse(handle.read())


def text_of(node, name):
    found = sexpr.find(node, name)
    return str(found[1]) if found and len(found) > 1 else ""


# --- 1. electrical rule check -----------------------------------------------------------

def erc(board, schematic, folder):
    report = os.path.join(folder, "erc.json")
    run(["sch", "erc", "--format", "json", "--severity-all", "--output", report, schematic])
    with open(report, encoding="utf-8") as handle:
        data = json.load(handle)
    found = [item for sheet in data.get("sheets", []) for item in sheet.get("violations", [])]
    counts = collections.Counter(item["severity"] for item in found)
    notes = sorted({"%s: %s" % (item["severity"], item["description"]) for item in found})
    return {"errors": counts.get("error", 0), "warnings": counts.get("warning", 0), "notes": notes,
            "pass": counts.get("error", 0) == 0}


# --- 2. design rule check ---------------------------------------------------------------

def drc(board, layout, folder):
    report = os.path.join(folder, "drc.json")
    run(["pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "--refill-zones",
         "--output", report, layout])
    with open(report, encoding="utf-8") as handle:
        data = json.load(handle)
    violations = data.get("violations", [])
    counts = collections.Counter(item["severity"] for item in violations)
    kinds = collections.Counter("%s: %s" % (item["severity"], item["description"]) for item in violations)
    unconnected = len(data.get("unconnected_items", []))
    parity = data.get("schematic_parity", [])
    parity_kinds = collections.Counter("%s: %s" % (item["severity"], item["description"]) for item in parity)
    return {"errors": counts.get("error", 0), "warnings": counts.get("warning", 0),
            "unconnected": unconnected, "parity": len(parity),
            "notes": ["%d x %s" % (count, kind) for kind, count in sorted(kinds.items())],
            "parity_notes": ["%d x %s" % (count, kind) for kind, count in sorted(parity_kinds.items())],
            "pass": counts.get("error", 0) == 0 and unconnected == 0 and not parity}


# --- 3. the board's nets against the schematic's netlist --------------------------------

def schematic_nets(schematic, folder):
    netlist = os.path.join(folder, "netlist.net")
    run(["sch", "export", "netlist", "--format", "kicadsexpr", "--output", netlist, schematic])
    tree = load(netlist)
    nets = {}
    for net in sexpr.find_all(sexpr.find(tree, "nets"), "net"):
        name = text_of(net, "name")
        nets[name] = {(text_of(node, "ref"), text_of(node, "pin")) for node in sexpr.find_all(net, "node")}
    parts = {}
    for part in sexpr.find_all(sexpr.find(tree, "components"), "comp"):
        parts[text_of(part, "ref")] = text_of(part, "footprint")
    return nets, parts


def footprints_of(tree):
    """[(reference, library id, x, y, rotation, [pad nodes])] for a board."""
    result = []
    for footprint in sexpr.find_all(tree, "footprint"):
        reference = ""
        for prop in sexpr.find_all(footprint, "property"):
            if str(prop[1]) == "Reference":
                reference = str(prop[2])
        at = sexpr.find(footprint, "at")
        rotation = float(at[3]) if len(at) > 3 else 0.0
        result.append((reference, str(footprint[1]), float(at[1]), float(at[2]), rotation,
                       sexpr.find_all(footprint, "pad")))
    return result


def board_nets(tree):
    nets = {}
    parts = {}
    for reference, lib_id, _x, _y, _rotation, pads in footprints_of(tree):
        parts[reference] = lib_id
        for pad in pads:
            number = str(pad[1])
            net = sexpr.find(pad, "net")
            if not number or net is None:
                continue
            nets.setdefault(str(net[-1]), set()).add((reference, number))
    return nets, parts


def compare_nets(schematic, layout_tree, folder):
    wanted, wanted_parts = schematic_nets(schematic, folder)
    found, found_parts = board_nets(layout_tree)
    problems = []
    for name in sorted(set(wanted) | set(found)):
        if wanted.get(name, set()) != found.get(name, set()):
            problems.append("net %s: schematic %s, board %s" % (
                name, sorted(wanted.get(name, set())), sorted(found.get(name, set()))))
    for reference in sorted(set(wanted_parts) | set(found_parts)):
        if wanted_parts.get(reference) != found_parts.get(reference):
            problems.append("part %s: schematic %s, board %s" % (
                reference, wanted_parts.get(reference), found_parts.get(reference)))
    joined = sum(1 for name in wanted if not name.startswith("unconnected-"))
    pins = sum(len(nodes) for nodes in wanted.values())
    return {"nets": len(wanted), "joined_nets": joined, "pins": pins, "parts": len(wanted_parts),
            "problems": problems, "pass": not problems}


# --- 4. the module's pads against the drawing -------------------------------------------

def outline_box(tree):
    xs, ys = [], []
    for kind in ("gr_line", "gr_arc", "gr_rect"):
        for shape in sexpr.find_all(tree, kind):
            if text_of(shape, "layer") != "Edge.Cuts":
                continue
            for key in ("start", "mid", "end"):
                point = sexpr.find(shape, key)
                if point:
                    xs.append(float(point[1]))
                    ys.append(float(point[2]))
    return min(xs), min(ys), max(xs), max(ys)


def check_pads(layout_tree, drawing):
    problems = []
    left, top, right, bottom = outline_box(layout_tree)
    module = [entry for entry in footprints_of(layout_tree) if entry[0] == "U1"][0]
    _ref, _lib, fx, fy, rotation, pads = module
    if rotation:
        problems.append("the module is rotated %s degrees; this check expects 0" % rotation)
    rows = collections.defaultdict(list)
    sizes = {}
    for pad in pads:
        at = sexpr.find(pad, "at")
        size = sexpr.find(pad, "size")
        x, y = fx + float(at[1]) - left, fy + float(at[2])
        rows[round(y, 4)].append(x)
        sizes[round(y, 4)] = (float(size[1]), float(size[2]))
    if abs((right - left) - drawing["length"]) > TOLERANCE:
        problems.append("board length %.3f, module length %.3f" % (right - left, drawing["length"]))
    if len(rows) != 2:
        problems.append("%d lines of pads, expected 2" % len(rows))
        return {"problems": problems, "pass": False, "measured": {}}
    measured = {"board": "%.2f x %.2f" % (right - left, bottom - top), "pads": sum(len(v) for v in rows.values())}
    centre = sum(rows) / 2
    edges = (centre - drawing["width"] / 2, centre + drawing["width"] / 2)
    for y, xs in sorted(rows.items()):
        xs.sort()
        if len(xs) != drawing["per_side"]:
            problems.append("%d pads in the line at y %.2f, expected %d" % (len(xs), y, drawing["per_side"]))
        if abs(xs[0] - drawing["first"]) > TOLERANCE:
            problems.append("first pad %.3f from the USB-C end, drawing %.3f" % (xs[0], drawing["first"]))
        for a, b in zip(xs, xs[1:]):
            if abs((b - a) - drawing["pitch"]) > TOLERANCE:
                problems.append("pitch %.3f, drawing %.3f" % (b - a, drawing["pitch"]))
                break
    measured["first"] = "%.3f" % min(min(xs) for xs in rows.values())
    line_a, line_b = sorted(rows)
    if drawing["mount"] == "headers":
        if abs((line_b - line_a) - drawing["rows"]) > TOLERANCE:
            problems.append("rows %.3f apart, drawing %.3f" % (line_b - line_a, drawing["rows"]))
        measured["rows"] = "%.3f" % (line_b - line_a)
    else:
        # A land is longer than a castellation. The line of castellation centres must lie
        # inside each land, and each land must reach out beyond the module's edge.
        for y, edge, sign in ((line_a, edges[0], -1), (line_b, edges[1], 1)):
            half = sizes[y][1] / 2
            castellation = edge - sign * (drawing["width"] - drawing["rows"]) / 2
            if not (y - half + 0.3 <= castellation <= y + half - 0.3):
                problems.append("the castellation line at %.3f is outside the land %.3f to %.3f"
                                % (castellation, y - half, y + half))
            beyond = sign * (y + sign * half - edge)
            if beyond < 0.8:
                problems.append("a land reaches only %.2f mm beyond the module's edge" % beyond)
            measured["land beyond edge"] = "%.2f" % beyond
        castellations = (edges[1] - edges[0]) - (drawing["width"] - drawing["rows"])
        measured["rows"] = "%.3f" % castellations
    # The module must sit inside the board on its long sides and flush at both short ends.
    if edges[0] - top < -TOLERANCE or bottom - edges[1] < -TOLERANCE:
        problems.append("the module overhangs a long side of the board")
    return {"problems": problems, "pass": not problems, "measured": measured}


def strip_places(layout_tree):
    """Where each part of the fixed side sits, measured from the board's corner at the
    USB-C end on the connector side: {reference: (along, in from the edge, rotation)}."""
    left, _top, _right, bottom = outline_box(layout_tree)
    return {ref: (round(x - left, 3), round(bottom - y, 3), rotation)
            for ref, _lib, x, y, rotation, _pads in footprints_of(layout_tree) if ref != "U1"}


def compare_strips(places):
    (first, a), (second, b) = sorted(places.items())
    problems = ["%s: %s on %s, %s on %s" % (ref, a.get(ref), first, b.get(ref), second)
                for ref in sorted(set(a) | set(b)) if a.get(ref) != b.get(ref)]
    return {"parts": len(a), "problems": problems, "pass": not problems}


# --- 5. exports --------------------------------------------------------------------------

def exports(name, schematic, layout, folder, images, render):
    made = []
    gerbers = os.path.join(folder, "gerbers")
    os.makedirs(gerbers, exist_ok=True)
    jobs = [
        ("schematic PDF", ["sch", "export", "pdf", "--output", os.path.join(folder, name + "-schematic.pdf"), schematic]),
        ("Gerbers", ["pcb", "export", "gerbers", "--output", gerbers + "/",
                     "--layers", "F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts", layout]),
        ("drill files", ["pcb", "export", "drill", "--output", gerbers + "/", "--format", "excellon",
                         "--excellon-separate-th", "--generate-map", "--map-format", "pdf", layout]),
        ("position file", ["pcb", "export", "pos", "--output", os.path.join(folder, name + "-positions.csv"),
                           "--format", "csv", "--units", "mm", "--side", "both", layout]),
        ("parts list", ["sch", "export", "bom", "--output", os.path.join(folder, name + "-bom.csv"),
                        "--fields", "Reference,Value,Footprint,${QUANTITY},Note",
                        "--labels", "Refs,Value,Footprint,Qty,Note",
                        "--group-by", "Value,Footprint,Note", schematic]),
    ]
    if render:
        os.makedirs(images, exist_ok=True)
        common = ["--quality", "high", "--background", "opaque", "--define-var", MODELS]
        flat = ["--width", "1400", "--height", "1000"] + common
        tilted = ["--width", "1200", "--height", "860", "--perspective", "--zoom", "0.8"] + common
        jobs += [
            ("top view", ["pcb", "render", "--output", os.path.join(images, "top.png"), "--side", "top"] + flat + [layout]),
            ("bottom view", ["pcb", "render", "--output", os.path.join(images, "bottom.png"), "--side", "bottom"] + flat + [layout]),
            ("angled view", ["pcb", "render", "--output", os.path.join(images, "angled.png"), "--side", "top",
                             "--rotate", "-50,0,-25"] + tilted + [layout]),
        ]
    problems = []
    for label, arguments in jobs:
        done = run(arguments, timeout=600)
        if done.returncode != 0:
            problems.append("%s: %s" % (label, done.stdout.strip().splitlines()[-1:] or done.returncode))
        else:
            made.append(label)
    return {"made": made, "problems": problems, "pass": not problems}


def main():
    global OUT
    render = "--no-render" not in sys.argv
    folders = [a for a in sys.argv[1:] if not a.startswith("--")]
    if folders:
        OUT = os.path.abspath(folders[0])
    results = {}
    places = {}
    for board, drawing in DRAWINGS.items():
        name = drawing["file"]
        home = os.path.join(HERE, drawing["folder"])
        schematic = os.path.join(home, name + ".kicad_sch")
        layout = os.path.join(home, name + ".kicad_pcb")
        folder = os.path.join(OUT, board)
        os.makedirs(folder, exist_ok=True)
        tree = load(layout)
        places[board] = strip_places(tree)
        results[board] = {
            "1 ERC": erc(board, schematic, folder),
            "2 DRC": drc(board, layout, folder),
            "3 nets": compare_nets(schematic, tree, folder),
            "4 pads": check_pads(tree, drawing),
            "5 exports": exports(name, schematic, layout, folder, os.path.join(home, "images"), render),
        }
    results["both boards"] = {"6 same strip": compare_strips(places)}
    with open(os.path.join(OUT, "check-results.json"), "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, sort_keys=True)
    good = True
    for board, checks in results.items():
        print(board)
        for label, result in checks.items():
            good = good and result["pass"]
            facts = ", ".join("%s %s" % (key, value) for key, value in result.items()
                              if key not in ("pass", "notes", "parity_notes", "problems", "made", "measured"))
            if "measured" in result:
                facts = ", ".join("%s %s" % pair for pair in result["measured"].items())
            if "made" in result:
                facts = ", ".join(result["made"])
            print("  %-12s %-4s %s" % (label, "pass" if result["pass"] else "FAIL", facts))
            for line in result.get("notes", []) + result.get("parity_notes", []) + result.get("problems", []):
                print("               - %s" % line)
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
