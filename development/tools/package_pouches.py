"""Produce a standalone MO2 archive from a Release build of Body Pouches 2."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
DEV = ROOT / "development"
sys.path.insert(0, str(DEV / "tools"))
from pouch_records import body_pouches

ARCHIVE = "Body-Pouches-2-2.0.0-alpha.2.zip"
SETTINGS = "SKSE/Plugins/bodypouches/bodypouches2.json"
PLUGIN = "SKSE/Plugins/BodyPouches.dll"
DOCS = "docs/Body-Pouches-2/"
LICENSES = {"commonlibsse": "LICENSE", "fmt": "LICENSE", "spdlog": "LICENSE",
            "rapidcsv": "LICENSE", "nlohmann_json": "LICENSE.MIT"}


def contents(binary: Path, deps: Path):
    dll = (binary / "BodyPouches.dll").read_bytes()
    expected = (b"SKSEPlugin_Query", b"SKSEPlugin_Load", b"BodyPouches2_GetFlags",
                b"BodySlots_QueryPlayerInterface")
    if not dll.startswith(b"MZ") or not all(marker in dll for marker in expected):
        raise ValueError("Expected the BP2 VRIF consumer, check the Release directory")
    files = {
        PLUGIN: dll,
        "BodyPouches.esp": body_pouches(),
        SETTINGS: (DEV / "src/main/resources" / SETTINGS).read_bytes(),
        DOCS + "README.ru.md": (DEV / "docs/body-pouches-2.ru.md").read_bytes(),
        DOCS + "LICENSE.txt": (ROOT / "LICENSE").read_bytes(),
    }
    for name, filename in LICENSES.items():
        # Source tarballs and Windows checkouts can use different line endings.
        notice = (deps / (name + "-src") / filename).read_bytes()
        files[DOCS + "licenses/" + name + ".txt"] = notice.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    return files


def archive(files, filename: Path):
    with zipfile.ZipFile(filename, "x") as output:
        for path, data in sorted(files.items()):
            entry = zipfile.ZipInfo(path, (2026, 1, 1, 0, 0, 0))
            entry.create_system = 0
            entry.external_attr = 0x20
            output.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(filename) as check:
        if (check.testzip() or sorted(check.namelist()) != sorted(files)
                or any(check.read(path) != data for path, data in files.items())):
            raise ValueError(f"Archive validation failed for {filename}")
    return sha256(filename.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin", required=True, type=Path, help="Release directory")
    parser.add_argument("--deps", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="new output directory")
    args = parser.parse_args()
    files = contents(args.bin, args.deps)
    args.output.mkdir(parents=True, exist_ok=False)
    digest = archive(files, args.output / ARCHIVE)
    line = digest + "  " + ARCHIVE
    (args.output / "SHA256SUMS.txt").write_text(line + "\n", encoding="ascii", newline="\n")
    print(line)


if __name__ == "__main__":
    main()
