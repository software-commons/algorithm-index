"""Build an internal research kit. The data archive never supplies code."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import commons_engine

from tools.check_research import check
from tools.inventory import KIT_TERMS, ROOT, read
from tools.projection import project


def checksum(raw):
    return sha256(raw).hexdigest()


def build(policy):
    reader = Path(commons_engine.__file__).resolve().parents[1]
    entries = {}
    for name, expected in read(ROOT / "tools/reader-files.json").items():
        raw = (reader / name).read_bytes()
        if checksum(raw) != expected:
            raise ValueError(f"unexpected reader file {name}")
        entries[name if "/" in name else "commons_engine/" + name] = raw
    if commons_engine.VERSION != "1.1.1":
        raise ValueError("unexpected reader version")
    check(policy)
    for name in ("algorithm_index/__init__.py", "algorithm_index/__main__.py",
                 "algorithm_index/withdrawal.py", "OFFLINE.md", *KIT_TERMS):
        entries[name] = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    entries["research.zip"] = project()
    entries["SHA256SUMS"] = "".join(f"{checksum(data)}  {name}\n"
                                     for name, data in sorted(entries.items())).encode()
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, raw in sorted(entries.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    return buffer.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.suffix != ".zip":
        parser.error("provide a new ZIP output path")
    raw = build(args.policy)
    with args.output.open("xb") as destination:
        destination.write(raw)
    print(checksum(raw), args.output.name)
