"""Check the bag geometry, recipe, SKSE entry points and installation tree."""
import argparse
import ctypes as ct
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile

DEV = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(DEV/"tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from esp import parse, u32
from test_authored_potion_pouch import AuthoredPouch  # Include overlay checks in CTest.
from pouch_records import body_pouches, BAG
from package_pouches import archive, contents, SETTINGS, PLUGIN, DOCS, LICENSES


class PluginData(unittest.TestCase):
    def test_hand_reaches_bag_neck(self):
        settings=json.loads((DEV/"src/main/resources/SKSE/Plugins/bodypouches/bodypouches2.json").read_bytes())
        self.assertEqual(settings["holderModel"],"Plants\\CoinBagLarge.nif")
        self.assertEqual(settings["rotationDegrees"],[0,0,0])
        self.assertEqual(settings["regionCenter"],[0,0,16])
        self.assertEqual([a+b for a,b in zip(settings["position"],settings["regionCenter"])],[18,0,-4])

    def test_wearable_recipe(self):
        rows=parse(body_pouches())
        self.assertEqual(set(rows),{BAG,BAG+1})
        tag,bag=rows[BAG]
        self.assertEqual(tag,b"ARMO")
        self.assertEqual(struct.unpack("<II",bag[b"BOD2"][0]),(1<<30,2))
        self.assertEqual(bag[b"MOD2"],bag[b"MOD4"])
        self.assertEqual(bag[b"MOD2"],[b"Plants\\CoinBagLarge.nif\0"])
        self.assertEqual(u32(bag[b"RNAM"][0]),0x19)
        tag,recipe=rows[BAG+1]
        self.assertEqual(tag,b"COBJ")
        self.assertEqual(u32(recipe[b"CNAM"][0]),BAG)
        self.assertEqual(u32(recipe[b"COCT"][0]),2)
        self.assertEqual(u32(recipe[b"BNAM"][0]),0x7866A)
        self.assertEqual([struct.unpack("<II",v) for v in recipe[b"CNTO"]],[(0xDB5D2,1),(0x800E4,1)])
        self.assertEqual(recipe[b"NAM1"],[b"\1\0"])


    def test_truncated_rejected(self):
        with self.assertRaises(ValueError):
            parse(body_pouches()[:-1])

    def test_wrong_module_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)
            (path/"BodyPouches.dll").write_bytes(b"MZSKSEPlugin_Load SKSEPlugin_Query")
            with self.assertRaises(ValueError):
                contents(path,path)


class PluginInfo(ct.Structure):
    _fields_ = [("info_version",ct.c_uint32),("name",ct.c_char_p),("version",ct.c_uint32)]


class Runtime(unittest.TestCase):
    def test_edition_and_sdk(self):
        dll=BIN/"BodyPouches.dll"
        binary=dll.read_bytes()
        self.assertIn(b"BodySlots_QueryPlayerInterface",binary)
        for forbidden in (b"BodySlots_QueryStockGrabInterface",b"vrikslots.ini",b"higgs_vr.dll"):
            self.assertNotIn(forbidden,binary.lower() if forbidden.islower() else binary)
        lib=ct.CDLL(str(dll))
        query=lib.SKSEPlugin_Query
        query.argtypes=[ct.c_void_p,ct.POINTER(PluginInfo)]
        query.restype=ct.c_bool
        self.assertFalse(query(None,None))
        for version,editor,expected in ((0x010400F1,0,True),(0x010400F0,0,False),
                                        (0x010400F1,1,False),(0x01050610,0,False)):
            request=(ct.c_uint32*24)(0x020000C0,version,0,editor)
            info=PluginInfo()
            self.assertEqual(query(ct.byref(request),ct.byref(info)),expected)
            self.assertEqual((info.name,info.version,info.info_version),(b"BodyPouches",200,1))
        flags=lib.BodyPouches2_GetFlags
        flags.argtypes=[]
        flags.restype=ct.c_uint32
        self.assertEqual(flags(),0)

    def test_license_line_endings(self):
        with tempfile.TemporaryDirectory() as folder:
            sets=[]
            for variant,eol in (("windows",b"\r\n"),("tarball",b"\n")):
                deps=Path(folder)/variant
                for name,filename in LICENSES.items():
                    path=deps/(name+"-src")/filename
                    path.parent.mkdir(parents=True)
                    path.write_bytes(name.encode()+eol+b"Notice"+eol)
                sets.append(contents(BIN,deps))
            self.assertEqual(sets[0],sets[1])
            for name in LICENSES:
                self.assertEqual(sets[0][DOCS+"licenses/"+name+".txt"],name.encode()+b"\r\nNotice\r\n")

    def test_independent_archive(self):
        files=contents(BIN,DEPS)
        self.assertEqual({name for name in files if not name.startswith(DOCS)},
                         {PLUGIN,SETTINGS,"BodyPouches.esp"})
        self.assertEqual(files["BodyPouches.esp"],body_pouches())
        self.assertTrue(all(files.values()))
        self.assertEqual(len(files),10)
        with tempfile.TemporaryDirectory() as folder:
            a,b=[Path(folder)/(n+".zip") for n in ("a","b")]
            self.assertEqual(archive(files,a),archive(files,b))
            with self.assertRaises(FileExistsError):
                archive(files,a)
            with zipfile.ZipFile(a) as z:
                self.assertEqual(z.namelist(),sorted(files))
                self.assertEqual(z.read(SETTINGS), (DEV/"src/main/resources"/SETTINGS).read_bytes())


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--bin",type=Path)
    parser.add_argument("--deps",type=Path)
    args=parser.parse_args()
    if bool(args.bin)!=bool(args.deps):
        parser.error("pass --bin and --deps together")
    if args.bin:
        BIN,DEPS=args.bin.resolve(),args.deps.resolve()
    else:
        del Runtime
    unittest.main(argv=[sys.argv[0]],verbosity=2)
