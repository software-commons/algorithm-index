"""Bounded AI-1 experiments. This module does not issue evidence decisions."""

from hashlib import sha256
import json


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(row, names):
    require(type(row) is dict and row.keys() == set(names.split()), "expected " + names)


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(value):
    return sha256(encode(value)).hexdigest()


def parse(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate JSON key")
        return obj

    def invalid(token):
        raise ValueError("expected finite JSON numbers")

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)
