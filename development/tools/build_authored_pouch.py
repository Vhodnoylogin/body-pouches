#!/usr/bin/env python3
"""Compile a Morphbench potion-pouch project into an ESP and a Body Pouches 2 preset."""
import argparse
from dataclasses import dataclass
import json
import math
from struct import pack, unpack
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "development/tools"))
from pouch_records import body_pouches


FORMAT = "vrif-potion-pouch"
MAX_PROJECT_BYTES = 64 * 1024
PRESET = Path("SKSE/Plugins/bodypouches/bodypouches2.json")
KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\/-]{0,62}")


@dataclass(frozen=True)
class Pouch:
    name: str
    mesh: str
    biped_slot: int
    settings_json: str


def exact_object(value, fields, label):
    if not isinstance(value, dict) or value.keys() != set(fields.split()):
        raise ValueError(f"{label} has missing or unknown fields")


def printable(value, maximum):
    return (isinstance(value, str) and 0 < len(value) <= maximum and value == value.strip()
            and all(" " <= char <= "~" for char in value))


def relative_nif(value):
    return (isinstance(value, str) and len(value) <= 240 and value.lower().endswith(".nif")
            and not re.search(r"[\\:\x00-\x1f\x7f]", value)
            and all(part not in {"", ".", ".."} for part in value.split("/")))


def game_mesh(value):
    return (printable(value, 191) and relative_nif(value) and ".." not in value
            and not value.lower().startswith(("meshes/", "data/meshes/")) and not re.search(r'[<>"|?*]', value)
            and not any(part.endswith((".", " ")) for part in value.split("/")))


def number(value, lower, upper):
    return type(value) in (int, float) and lower <= value <= upper and math.isfinite(value)


def vector(value, limit):
    return isinstance(value, list) and len(value) == 3 and all(number(n, -limit, limit) for n in value)


def decode(project):
    exact_object(project, "format version units space model mesh equipment placement zone", "pouch project")
    if (project["format"] != FORMAT or type(project["version"]) is not int or project["version"] != 1
            or project["units"] != "skyrim-engine-unit" or project["space"] != "nif-model-local"):
        raise ValueError("expected a version 1 VRIF potion pouch in Skyrim units and NIF model coordinates")
    if not relative_nif(project["model"]) or not game_mesh(project["mesh"]):
        raise ValueError("expected catalogue and Data/Meshes-relative .nif paths")

    equipment = project["equipment"]
    exact_object(equipment, "name bipedSlot", "equipment")
    name, biped_slot = equipment["name"], equipment["bipedSlot"]
    if not printable(name, 80) or type(biped_slot) is not int or not 30 <= biped_slot <= 61:
        raise ValueError("inventory name must use printable ASCII and biped slot must be 30–61")

    placement = project["placement"]
    exact_object(placement, "anchor position rotationDegrees", "placement")
    if (not printable(placement["anchor"], 95) or not vector(placement["position"], 500)
            or not vector(placement["rotationDegrees"], 360)):
        raise ValueError("invalid body anchor, position or rotation")

    zone = project["zone"]
    exact_object(zone, "key center radius", "zone")
    if (not isinstance(zone["key"], str) or not KEY.fullmatch(zone["key"])
            or not vector(zone["center"], 500) or not number(zone["radius"], 1, 50)):
        raise ValueError("invalid access zone key, center or radius")

    mesh = project["mesh"].replace("/", "\\")
    # Model Zones exports float32 placement, matching the in-game representation.
    def f32(n):
        return unpack("<f", pack("<f", n))[0]

    settings = {"anchor": placement["anchor"],
                "position": list(map(f32, placement["position"])),
                "rotationDegrees": list(map(f32, placement["rotationDegrees"])),
                "holderModel": mesh, "regionCenter": list(map(f32, zone["center"])),
                "radius": f32(zone["radius"])}
    return Pouch(name, mesh, biped_slot, json.dumps(settings, indent=2, allow_nan=False) + "\n")


def unique_fields(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("pouch project contains a duplicate field")
    return result


def read_project(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_PROJECT_BYTES + 1)
    if len(raw) > MAX_PROJECT_BYTES:
        raise ValueError("pouch project exceeds 64 KiB")
    return decode(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields))


def compile_project(project_path, destination):
    pouch = read_project(project_path)
    plugin = body_pouches(name=pouch.name, model=pouch.mesh, biped_slot=pouch.biped_slot)
    destination = destination.resolve()
    if destination.exists() or destination == ROOT or ROOT in destination.parents:
        raise ValueError("choose a fresh output directory outside the Body Pouches source checkout")

    with TemporaryDirectory(prefix=".authored-pouch-", dir=destination.parent) as temporary:
        staging = Path(temporary) / "pouch"
        settings = staging / PRESET
        settings.parent.mkdir(parents=True)
        settings.write_text(pouch.settings_json, encoding="utf-8", newline="\n")
        (staging / "BodyPouches.esp").write_bytes(plugin)
        staging.rename(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="vrif-potion-pouch.json downloaded from Morphbench")
    parser.add_argument("--output", type=Path, required=True, help="fresh output directory in an existing parent")
    arguments = parser.parse_args()
    try:
        compile_project(arguments.project, arguments.output)
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))
    print(f"Created BodyPouches.esp and {PRESET.as_posix()} in {arguments.output}")


if __name__ == "__main__":
    main()
