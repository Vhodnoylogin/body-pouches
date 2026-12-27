"""Verify an authored potion bag's cross-filesystem equipment and slot contract offline."""
import copy
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

DEV = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(DEV / "tools"))
from esp import parse, u32
from pouch_records import body_pouches, BAG
from build_authored_pouch import read_project

COMPILER = DEV / "tools/build_authored_pouch.py"
PROJECT = {"format": "vrif-potion-pouch", "version": 1, "units": "skyrim-engine-unit",
           "space": "nif-model-local", "model": "Bags/TestPouch.nif", "mesh": "Bags/TestPouch.nif",
           "equipment": {"name": "Test Potion Pouch", "bipedSlot": 55},
           "placement": {"anchor": "NPC Pelvis [Pelv]", "position": [18, 0, -4], "rotationDegrees": [5, 0, 0]},
           "zone": {"key": "potion-opening", "center": [2.5, 4, 6], "radius": 9}}


class AuthoredPouch(unittest.TestCase):
    def compile(self, root, project, name="compiled"):
        source = root / "author.json"
        source.write_text(json.dumps(project), encoding="utf-8")
        output = root / name
        result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(COMPILER), str(source), "--output", str(output)],
                                capture_output=True, text=True, encoding="utf-8", timeout=15)
        return output, result

    def test_authored_record_and_runtime_preset_keep_the_fixed_bag_identity(self):
        with TemporaryDirectory() as temp:
            output, result = self.compile(Path(temp), PROJECT)
            self.assertEqual(result.returncode, 0, result.stderr)
            records = parse((output / "BodyPouches.esp").read_bytes())
            self.assertEqual(set(records), {BAG, BAG+1})
            self.assertEqual(records[BAG+1], parse(body_pouches())[BAG+1])
            self.assertEqual(u32(records[BAG+1][1][b"CNAM"][0]), BAG)
            kind, bag = records[BAG]
            self.assertEqual(kind, b"ARMO")
            self.assertEqual(bag[b"FULL"], [b"Test Potion Pouch\0"])
            self.assertEqual(struct.unpack("<II", bag[b"BOD2"][0]), (1 << (55 - 30), 2))
            mesh = "Bags\\TestPouch.nif"
            self.assertEqual(bag[b"MOD2"], [mesh.encode()+b"\0"])
            self.assertEqual(bag[b"MOD4"], bag[b"MOD2"])
            preset = json.loads((output / "SKSE/Plugins/bodypouches/bodypouches2.json").read_text(encoding="utf-8"))
            self.assertEqual(preset, {**PROJECT["placement"], "holderModel": mesh,
                                     "regionCenter": PROJECT["zone"]["center"], "radius": PROJECT["zone"]["radius"]})

    def test_decimal_geometry_is_rounded_like_morphbench(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "input.json"
            config = copy.deepcopy(PROJECT)
            config["placement"]["rotationDegrees"][0] = 5.137
            path.write_text(json.dumps(config), encoding="utf-8")
            preset = json.loads(read_project(path).settings_json)
            self.assertEqual(preset["rotationDegrees"][0], 5.13700008392334)

    def test_duplicate_field_and_oversize(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "input.json"
            for raw in ('{"ver\\u0073ion":1,' + json.dumps(PROJECT)[1:], " "*65536 + json.dumps(PROJECT)):
                path.write_text(raw, encoding="utf-8")
                with self.assertRaises(ValueError):
                    read_project(path)

    def test_invalid_geometry_and_equipment_emit_no_output(self):
        errors = (("zone", "radius", -1), ("zone", "center", [0, 0, 501]),
                  ("equipment", "bipedSlot", 62), ("equipment", "bipedSlot", True))
        with TemporaryDirectory() as temp:
            for section, key, value in errors:
                with self.subTest(section=section, key=key, value=value):
                    invalid = copy.deepcopy(PROJECT)
                    invalid[section][key] = value
                    output, result = self.compile(Path(temp), invalid)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(output.exists())

    def test_unsafe_mesh_and_existing_output_are_rejected(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for mesh in ("../invalid.nif", "Plants/Foo..Bar.nif", "Data/Meshes/Plants/Bags.nif"):
                output, result = self.compile(root, {**PROJECT, "mesh": mesh})
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(output.exists())
            output.mkdir()
            marker = output / "BodyPouches.esp"
            marker.write_bytes(b"already here")
            _, result = self.compile(root, PROJECT)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(marker.read_bytes(), b"already here")


if __name__ == "__main__":
    unittest.main()
