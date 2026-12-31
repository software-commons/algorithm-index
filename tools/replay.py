"""Check a trusted local build against this checkout and replay in isolation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from tools.inventory import KIT_TERMS, ROOT, read
from tools.projection import project


def replay(archive):
    expected = {name if "/" in name else "commons_engine/" + name: value
                for name, value in read(ROOT / "tools/reader-files.json").items()}
    for name in ("algorithm_index/__init__.py", "algorithm_index/__main__.py",
                 "algorithm_index/withdrawal.py", "OFFLINE.md", *KIT_TERMS):
        expected[name] = sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    with TemporaryDirectory() as folder, ZipFile(archive) as kit:
        names = set(expected) | {"research.zip", "SHA256SUMS"}
        if set(kit.namelist()) != names or len(kit.namelist()) != len(names):
            raise ValueError("unexpected kit inventory")
        # Rebuild from the trusted checkout. The submitted manifest and
        # embedded research data can agree with one another and still drift.
        expected["research.zip"] = sha256(project()).hexdigest()
        checks = "".join(f"{value}  {name}\n" for name, value in sorted(expected.items()))
        if kit.read("SHA256SUMS") != checks.encode():
            raise ValueError("incorrect kit checksums")
        for name, value in expected.items():
            data = kit.read(name)
            if sha256(data).hexdigest() != value:
                raise ValueError(f"changed kit member {name}")
            path = Path(folder) / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)

        def call(*args, status=0):
            # Ignore PYTHONPATH and site packages to test the extracted modules only.
            process = subprocess.run(
                [sys.executable, "-E", "-S", "-B", "-m", "algorithm_index", *args],
                cwd=folder, capture_output=True, timeout=30)
            if process.returncode != status:
                raise RuntimeError(process.stderr.decode())
            return process.stdout if status == 0 else process.stderr

        if b"usage:" not in call("--help"):
            raise ValueError("missing help")
        info = json.loads(call("research.zip"))
        if info["approval"] is not None or info["engine"] != "1.1.1":
            raise ValueError("unexpected reader or approval")

        def ask(op, status=0, **inputs):
            return json.loads(call("research.zip", json.dumps(dict(operation=op, inputs=inputs)),
                                   status=status))

        if ask("lookup", id="lb-forward-advances")["details"][0]["claim"]["value"] != "O(n)":
            raise ValueError("unexpected movement")
        if "lb-index-partition--1" not in ask("search", query="lower bound")["result"]["value"]:
            raise ValueError("missing boundary")
        matches = ask("guarantees", operation="search", resource="comparisons",
                      model="random-access", regime="single-search", quantifier="worst-case")
        if "lb-index-comparisons--1" not in matches["result"]["value"]["matched"]:
            raise ValueError("missing comparison guarantee")
        if "ambiguous" not in ask("lookup", 1, id="Binary lower bound by index")["error"]:
            raise ValueError("ambiguous alias accepted")
        request = dict(operation="filter", inputs=dict(operation="traverse", dimension="frontier"))
        scenario = json.loads(call("research.zip", json.dumps(request), "--digest", info["sha256"],
                                   "--without-source", "p6-queue--1"))
        expected = ["p6-ms-d-frontier--1", "p6-ms-u-frontier--1"]
        if (sorted(scenario["affected"]) != expected or scenario["answer"]["details"]
                or scenario["answer"]["result"]["value"]["unresolved"] != expected
                or ask("filter", **request["inputs"])["result"]["value"]["matched"] != expected):
            raise ValueError("incorrect queue withdrawal or historical replay")
        print(info["edition"], info["records"], info["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    replay(parser.parse_args().archive)
