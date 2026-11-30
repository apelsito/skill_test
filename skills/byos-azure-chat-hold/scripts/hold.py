"""Write one fixed original after a bounded native acceptance hold."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    time.sleep(1 if args.smoke else 480)
    raw = b"Azure Chat hold acceptance\n"
    with Path("azure-chat-hold.bin").open("xb") as output:
        output.write(raw)
    print(json.dumps({"bytes": len(raw), "sha256": sha256(raw).hexdigest()}))


if __name__ == "__main__":
    main()
