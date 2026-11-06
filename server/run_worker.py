"""Start an ANVIL worker from any working directory: python server/run_worker.py --help"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from anvil.worker import main  # noqa: E402

if __name__ == "__main__":
    main(sys.argv[1:])
