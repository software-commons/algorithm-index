"""Read a local research archive. Omit the JSON request to discover operations."""
import argparse
import sys

from commons_engine import DataError, UnsupportedOperation, encode, parse

from . import open_index, query
from .withdrawal import simulate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("request", nargs="?", help="JSON object or - for stdin")
    parser.add_argument("--digest", help="expected canonical knowledge document SHA-256")
    parser.add_argument("--without-source", action="append", metavar="ID--REVISION",
                        help="simulate removal of a source, repeatable with --digest and a request")
    args = parser.parse_args()
    try:
        if args.without_source and args.request is None:
            parser.error("--without-source requires a request")
        if not args.without_source:
            engine, files = open_index(args.archive, args.digest)
        if args.request is None:
            response = engine.describe()
        else:
            raw = sys.stdin.buffer.read(1048577) if args.request == "-" else args.request.encode()
            if len(raw) > 1048576:
                raise DataError("request exceeds 1 MiB")
            request = parse(raw)
            if args.without_source:
                response = simulate(args.archive, request, without_sources=args.without_source,
                                    expected=args.digest)
            else:
                response = query(engine, files, request)
        sys.stdout.buffer.write(encode(response))
        return 0
    except UnsupportedOperation as exc:
        error, status = str(exc), 3
    except (OSError, ValueError, TypeError, KeyError) as exc:
        error, status = str(exc), 1
    sys.stderr.buffer.write(encode({"error": error}))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
