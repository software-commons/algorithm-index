"""Read a local research archive. Omit the JSON request to discover operations."""
import argparse
import sys

from commons_engine import DataError, UnsupportedOperation, encode, parse

from . import open_index, query


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("request", nargs="?", help="JSON object or - for stdin")
    parser.add_argument("--digest", help="expected canonical knowledge document SHA-256")
    args = parser.parse_args()
    try:
        engine, files = open_index(args.archive, args.digest)
        if args.request is None:
            response = engine.describe()
        else:
            raw = sys.stdin.buffer.read(1048577) if args.request == "-" else args.request.encode()
            if len(raw) > 1048576:
                raise DataError("request exceeds 1 MiB")
            response = query(engine, files, parse(raw))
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
