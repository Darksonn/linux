#!/usr/bin/env python3
"""Verify that every CONFIG_* option requested in config fragments sticks in .config."""

import argparse
import re
import sys

SET_RE = re.compile(r"^(CONFIG_[A-Za-z0-9_]+)=(.*)$")
UNSET_RE = re.compile(r"^# (CONFIG_[A-Za-z0-9_]+) is not set$")


def parse_config(path):
    """Parse a Kconfig .config or fragment into {symbol: value}."""
    values = {}
    with open(path, "r", encoding="utf-8") as f:
        for line_no, raw_line in enumerate(f, start=1):
            line = raw_line.strip()
            if not line:
                continue
            m = SET_RE.match(line)
            if m:
                sym, val = m.group(1), m.group(2)
                values[sym] = val
                continue
            m = UNSET_RE.match(line)
            if m:
                values[m.group(1)] = "n"
                continue
            if line.startswith("#"):
                continue
            print(
                f"WARNING: {path}:{line_no}: unrecognized line: {line}",
                file=sys.stderr,
            )
    return values


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Check that all CONFIG_* options explicitly requested in config "
            "fragments match the resulting .config file."
        )
    )
    parser.add_argument("config", help="Path to resulting .config (e.g. out/.config)")
    parser.add_argument(
        "fragments",
        nargs="+",
        help="Config fragment paths in merge order (later fragments override earlier ones)",
    )
    args = parser.parse_args()

    expected = {}
    sources = {}
    for frag in args.fragments:
        for sym, val in parse_config(frag).items():
            expected[sym] = val
            sources[sym] = frag

    actual = parse_config(args.config)

    mismatches = []
    for sym, want in expected.items():
        got = actual.get(sym, "n")
        if got != want:
            mismatches.append((sym, want, got, sources[sym]))

    if mismatches:
        print(
            f"ERROR: {len(mismatches)} config option(s) did not match {args.config}:",
            file=sys.stderr,
        )
        for sym, want, got, src in mismatches:
            print(
                f"  {sym}: wanted={want} (from {src}), actual={got}",
                file=sys.stderr,
            )
        sys.exit(1)

    print(
        f"OK: all {len(expected)} requested config options match {args.config}."
    )


if __name__ == "__main__":
    main()
