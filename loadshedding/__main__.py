"""`python -m loadshedding` → the CLI."""
from __future__ import annotations

import sys

from loadshedding.cli import main

if __name__ == "__main__":
    sys.exit(main())
