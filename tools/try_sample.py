"""Runs Chat Beast with a fresh, temporary copy of the sample beast.

    python tools/try_sample.py

Changes made in the admin GUI go to the copy, which is deleted when the program stops.
"""

import argparse
import sys
import tempfile
from pathlib import Path

from chat_beast import app
from chat_beast.config import DEFAULT_PORT, copy_sample


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Chat Beast with a temporary copy of the sample beast."
    )
    parser.add_argument(
        "--port", type=int, default=DEFAULT_PORT, help="the local port (default: %(default)s)"
    )
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="chat-beast-") as temporary:
        folder = Path(temporary) / "beast"
        copy_sample(folder)
        return app.main(["--beast", str(folder), "--port", str(options.port)])


if __name__ == "__main__":
    sys.exit(main())
