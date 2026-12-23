"""Slice out/jacket.stl for the P1S and print it, using ShoulderRestWorkbench's slicer and printer code.

    uv run --project ../ShoulderRestWorkbench python scripts/print_jacket.py slice [--tilt -60]
    uv run --project ../ShoulderRestWorkbench python scripts/print_jacket.py print [--dry-run]

Look at a camera snapshot first (`srw printer snapshot`): the printer cannot tell whether its plate is empty.
"""

import argparse
import hashlib
import json
import math
import shutil
import struct
import subprocess
from pathlib import Path

from rest_workbench import printer, settings, slicing

ROOT = Path(__file__).resolve().parent.parent
STL = ROOT / "out" / "jacket.stl"
PROFILE = ROOT / "slicer" / "pla-jacket.toml"
TILT = -60.0  # degrees about X; negative raises the front, so the jacket stands on its back
SPOOL = 1  # ams_mapping slot: AMS slot A2, white PLA Basic


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tilted_stl(tilt: float, target: Path) -> None:
    """Write the (binary) STL rotated about X."""
    data = bytearray(STL.read_bytes())
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    count = struct.unpack_from("<I", data, 80)[0]
    if len(data) != 84 + 50 * count:
        raise ValueError(f"{STL} is not a binary STL")
    for i in range(count):
        for v in range(4):  # normal and three corners
            at = 84 + 50 * i + 12 * v
            x, y, z = struct.unpack_from("<3f", data, at)
            struct.pack_into("<3f", data, at, x, c * y - s * z, s * y + c * z)
    target.write_bytes(data)


def load_profile() -> slicing.SlicerProfile:
    import tomllib

    data = tomllib.loads(PROFILE.read_text())
    return slicing.SlicerProfile(
        name=PROFILE.stem,
        presets={k: data[k] for k in slicing.CATEGORIES},
        overrides={k: dict(data.get(f"{k}_overrides", {})) for k in slicing.CATEGORIES},
    )


def slice_jacket(tilt: float, work: Path, extra: dict[str, str]) -> Path:
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    model = work / "jacket.stl"
    tilted_stl(tilt, model)
    profile = load_profile()
    profile.overrides["process"].update(extra)
    files = {}
    for kind, category in slicing.CATEGORIES.items():
        preset = slicing.flatten_preset(category, profile.presets[kind], settings.slicer_profiles_dir())
        files[kind] = work / f"{kind}.json"
        files[kind].write_text(json.dumps(slicing.apply_overrides(preset, profile.overrides[kind]), indent=1))
    name = "mouse-jacket.gcode.3mf"
    done = subprocess.run(
        [*settings.slicer_command(), "--slice", "0", "--arrange", "1", "--orient", "0",
         "--load-settings", f"{files['printer']};{files['process']}",
         "--load-filaments", str(files["filament"]),
         "--outputdir", str(work), "--export-3mf", name, str(model)],
        capture_output=True, text=True, check=False)
    (work / "slicer.log").write_text(done.stdout + done.stderr)
    result_file = work / "result.json"
    result = json.loads(result_file.read_text()) if result_file.is_file() else {}
    output = work / name
    if done.returncode or result.get("return_code", -1) or not output.is_file():
        raise RuntimeError(f"Slicing failed: {result.get('error_string')} (see {work / 'slicer.log'})")
    slicing._check_applied(output, profile.overrides)
    plates = result["sliced_plates"]
    minutes = sum(p["main_predication"] for p in plates) / 60
    grams = sum(f["total_used_g"] for p in plates for f in p["filaments"])
    (work / "slice.json").write_text(json.dumps({"tilt": tilt, "stl": sha256(STL)}))
    warnings = [p["warning_message"] for p in plates if p.get("warning_message")]
    print(f"{output.relative_to(ROOT)}: tilt {tilt:g}, {minutes:.0f} min, {grams:.1f} g {warnings or ''}")
    return output


def print_jacket(work: Path, dry_run: bool) -> None:
    if json.loads((work / "slice.json").read_text())["stl"] != sha256(STL):
        raise SystemExit("The jacket changed since it was sliced; slice again")
    file = work / "mouse-jacket.gcode.3mf"
    job = printer.JobSettings.load()
    with printer.session() as session:
        plan = printer.plan(session.report, printer.slice_facts(file), [SPOOL])
        for line in plan.warnings:
            print("warning:", line)
        print("spool:", plan.material)
        if plan.problems:
            raise SystemExit("Not printing: " + "; ".join(plan.problems))
        if dry_run:
            print("Checks passed; nothing sent")
            return
        report = printer.start_print(session, file, file.name, job, plan.mapping)
        print("\n".join(printer.status_lines(printer.summarize(report))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["slice", "print"])
    parser.add_argument("--tilt", type=float, default=TILT)
    parser.add_argument("--work", type=Path, default=ROOT / "out" / "slice")
    parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="extra process setting")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.action == "slice":
        slice_jacket(args.tilt, args.work.resolve(), dict(item.split("=", 1) for item in args.set))
    else:
        print_jacket(args.work.resolve(), args.dry_run)
