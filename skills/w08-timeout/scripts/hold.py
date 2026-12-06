"""Exercise the existing signed script deadline with a bounded synthetic wait."""
import argparse
import hashlib
import json
from pathlib import Path
from time import sleep


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("timeout", "quick"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    if options.mode == "timeout":
        sleep(620)
    data = b"World 08 timeout recovery\n"
    options.output.write_bytes(data)
    print(json.dumps({"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}), flush=True)


if __name__ == "__main__":
    main()
