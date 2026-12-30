"""Run bounded AI-1 experiments. A matching trace cannot establish a general guarantee."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

from . import encode, parse, require
from .ledger import MAX_RECEIPT, MAX_REQUEST, OPERATIONS, examples, inventory, replay, trace


def read(path, limit):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, "input too large")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("operations")
    sub.add_parser("examples")
    sub.add_parser("inventory")
    run = sub.add_parser("run")
    run.add_argument("request", type=Path)
    run.add_argument("--save", type=Path, help="write a new receipt without overwriting an earlier file")
    verify = sub.add_parser("replay")
    verify.add_argument("receipt", type=Path)
    verify.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        if args.command == "run":
            result = trace(parse(read(args.request, MAX_REQUEST)))
            if args.save is not None:
                raw = encode(result)
                with args.save.open("xb") as out:
                    out.write(raw)
                result = dict(sha256=sha256(raw).hexdigest(), qualified=False)
        elif args.command == "replay":
            result = replay(read(args.receipt, MAX_RECEIPT), args.sha256)
        elif args.command == "examples":
            result = examples()
        elif args.command == "inventory":
            result = inventory()
        else:
            result = sorted(OPERATIONS)
        sys.stdout.buffer.write(encode(result))
    except (OSError, ValueError, RecursionError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
