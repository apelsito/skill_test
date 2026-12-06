"""Generate the fixed BYOS offline JSON acceptance original."""

import argparse
import json
from pathlib import Path

from humanize import intcomma


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.name != "result.json":
        parser.error("--output must name result.json")

    units = 1234
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        json.dump({"label": "Synthetic units", "units": units, "display": intcomma(units)},
                  output, sort_keys=True, separators=(",", ":"))
        output.write("\n")


if __name__ == "__main__":
    main()
