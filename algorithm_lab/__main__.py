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


class _Parser(argparse.ArgumentParser):
    """Keep request text, paths and pins out of usage errors."""

    def error(self, message):
        super().error("invalid command arguments (use --help for full option names)")

    def usage_error(self, message):
        super().error(message)


def main():
    parser = _Parser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("operations", allow_abbrev=False)
    sub.add_parser("examples", allow_abbrev=False)
    sub.add_parser("inventory", allow_abbrev=False)
    run = sub.add_parser("run", allow_abbrev=False)
    run.add_argument("request", type=Path)
    run.add_argument("--save", type=Path, action="append",
                     help="write a new receipt without overwriting an earlier file")
    verify = sub.add_parser("replay", allow_abbrev=False)
    verify.add_argument("receipt", type=Path)
    verify.add_argument("--sha256", action="append", required=True)
    args = parser.parse_args()
    if args.command == "run" and args.save is not None:
        if len(args.save) != 1:
            run.usage_error("supply --save only once")
        args.save = args.save[0]
    if args.command == "replay":
        if len(args.sha256) != 1:
            verify.usage_error("supply --sha256 only once")
        args.sha256 = args.sha256[0]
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
        parser.usage_error(str(exc))


if __name__ == "__main__":
    main()
