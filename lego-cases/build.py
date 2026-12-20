#!/usr/bin/env python3
"""Build every chassis, check it, and write what a printer and a browser can use.

Usage: build.py [output_dir] [name ...]      (default: out/ beside this file, every chassis)

Run it with a Python that has CadQuery 2.7.

A chassis is a file `lego-chassis/chassis.py` in a module's folder, anywhere under
`projects/modules/`. Its `design()` returns a `lego.Design`. For each one this writes
`<name>-tray.stl` and `<name>-lid.stl` (both as they print), the same two as STEP,
`<name>-bar-<n>.stl` for each spring bar it has, and `<name>-assembly.glb`: the chassis
with a stand-in for its board, the lid lifted, for looking at. It also writes the
coupon, as STL and STEP.

It stops with an error if a board's stand-in cuts into its tray or lid, if the lid or a
bar cuts into the tray, if a part is not one solid, or if a chassis is not the size its
studs say.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
MODULES = HERE.parent
sys.path.insert(0, str(HERE))

from lego import PITCH, PLATE, PLAY, ROOM, brick  # noqa: E402

TRAY_COLOUR = cq.Color(0.80, 0.82, 0.84)
LID_COLOUR = cq.Color(0.83, 0.16, 0.14)
BAR_COLOUR = cq.Color(0.95, 0.62, 0.10)
LIFT = 14.0   # how far the lid is lifted in the assembly view


def chassis_files() -> list[Path]:
    """Every chassis there is, in a steady order."""
    return sorted(MODULES.glob("**/lego-chassis/chassis.py"))


def load(path: Path):
    """The Design a chassis file makes."""
    name = "chassis_" + "_".join(path.relative_to(MODULES).parts[:-2]).replace(".", "_").replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    design = module.design()
    design.source = path.relative_to(MODULES).as_posix()
    return design


def designs(wanted=()) -> list:
    found = [load(path) for path in chassis_files()]
    return [d for d in found if not wanted or d.name in wanted]


def coupon():
    """A 2 by 4 brick, two plates tall: twenty minutes of printing to try the fit."""
    return brick(4, 2, 2)


def _solid_count(shape) -> int:
    return len(shape.val().Solids())


def _size(shape):
    b = shape.val().BoundingBox()
    return [round(b.xlen, 2), round(b.ylen, 2), round(b.zlen, 2)]


def _overlap(a, b) -> float:
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


def check(design) -> dict:
    case = design.case
    problems = []
    report = {"name": design.name, "source": getattr(design, "source", ""),
              "studs": [case.nx, case.ny], "plates": case.plates}
    report["tray"] = _size(design.tray)
    report["lid"] = _size(design.lid)
    want = [round(case.nx * PITCH - 2 * PLAY, 2), round(case.ny * PITCH - 2 * PLAY, 2)]
    if report["tray"][:2] != want or report["lid"][:2] != want:
        problems.append(f"footprint is {report['tray'][:2]} and {report['lid'][:2]}, not {want}")
    if abs(report["tray"][2] + report["lid"][2] - case.H - case.fit["stud_h"]
           - (case.rim_z - case.lid_z)) > 0.02:
        problems.append("the tray and lid do not add up to the chassis's height")
    if abs(case.H / PLATE - round(case.H / PLATE)) > 1e-6:
        problems.append("the height is not a whole number of plates")
    for label, shape in (("tray", design.tray), ("lid", design.lid)):
        count = _solid_count(shape)
        if count != 1:
            problems.append(f"the {label} is {count} solids, not one")
    clash = {}
    for name, solid, _ in design.board:
        for label, shape in (("tray", design.tray), ("lid", design.lid)):
            volume = _overlap(shape, solid)
            if volume > 0.01:
                clash[f"{name} in the {label}"] = round(volume, 2)
    if clash:
        problems.append(f"the board cuts into the chassis: {clash}")
    report["tray_lid_overlap_mm3"] = round(_overlap(design.tray, design.lid), 3)
    if report["tray_lid_overlap_mm3"] > 0.01:
        problems.append("the lid cuts into the tray")
    report["bars"] = []
    for number, bar in enumerate(design.bars, 1):
        placed = bar.placed()
        # A bar is drawn pressed into its socket by `PRESS`: that overlap is the spring,
        # and is not looked for here. It must clear everything else.
        for label, shape in (("tray", design.tray), ("lid", design.lid)):
            volume = _overlap(shape, placed)
            if volume > 0.01:
                problems.append(f"bar {number} cuts into the {label} by {volume:.2f} mm3")
        if _solid_count(bar.printed()) != 1:
            problems.append(f"bar {number} is not one solid")
        if bar.ceiling + 1.5 > case.lid_z:
            problems.append(f"bar {number} has no room to bow under the lid")
        report["bars"].append({"x": round(bar.x, 2), "slot": [round(bar.floor, 2), round(bar.ceiling, 2)],
                               "thick": bar.thick, "size": _size(bar.printed())})
    report["volume_cm3"] = {"tray": round(design.tray.val().Volume() / 1000, 1),
                            "lid": round(design.lid.val().Volume() / 1000, 1)}
    report["notes"] = list(design.notes)
    report["problems"] = problems
    return report


def export(design, out: Path) -> list[str]:
    case = design.case
    written = []
    parts = {"tray": design.tray, "lid": case.lid_as_printed(design.lid)}
    for label, shape in parts.items():
        for suffix in ("stl", "step"):
            path = out / f"{design.name}-{label}.{suffix}"
            if suffix == "stl":
                cq.exporters.export(shape, str(path), tolerance=0.02, angularTolerance=0.2)
            else:
                cq.exporters.export(shape, str(path))
            written.append(path.name)
    for number, bar in enumerate(design.bars, 1):
        path = out / f"{design.name}-bar-{number}.stl"
        cq.exporters.export(bar.printed(), str(path), tolerance=0.02, angularTolerance=0.2)
        written.append(path.name)
    # The viewer reads a .glb in metres, like the previews `fablab preview` makes.
    scale = 0.001
    assembly = cq.Assembly(name=design.name)
    assembly.add(design.tray.val().scale(scale), name="tray", color=TRAY_COLOUR)
    assembly.add(design.lid.val().translate(cq.Vector(0, 0, LIFT)).scale(scale),
                 name="lid", color=LID_COLOUR)
    for number, (name, solid, colour) in enumerate(design.board):
        if name.startswith(ROOM):
            continue
        assembly.add(solid.val().scale(scale), name=f"board{number}", color=cq.Color(*colour))
    for number, bar in enumerate(design.bars):
        assembly.add(bar.placed().val().scale(scale), name=f"bar{number}", color=BAR_COLOUR)
    path = out / f"{design.name}-assembly.glb"
    assembly.export(str(path), tolerance=0.0001, angularTolerance=0.4)
    written.append(path.name)
    return written


def main(argv) -> int:
    out = Path(argv[1]) if len(argv) > 1 else HERE / "out"
    out.mkdir(parents=True, exist_ok=True)
    failed = False
    reports = []
    for design in designs(set(argv[2:])):
        report = check(design)
        report["files"] = export(design, out)
        reports.append(report)
        print(f"{design.title}: {report['studs'][0]} x {report['studs'][1]} studs, "
              f"{report['plates']} plates; tray {report['tray']}, lid {report['lid']} mm"
              + (f"; {len(design.bars)} bars" if design.bars else ""))
        for problem in report["problems"]:
            failed = True
            print(f"  PROBLEM: {problem}")
    if not argv[2:]:
        piece = coupon()
        cq.exporters.export(piece, str(out / "coupon-2x4.stl"), tolerance=0.02, angularTolerance=0.2)
        cq.exporters.export(piece, str(out / "coupon-2x4.step"))
        print(f"coupon: {_size(piece)} mm")
        (out / "report.json").write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    print(f"written to {out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
