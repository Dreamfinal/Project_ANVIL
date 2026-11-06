"""Start the ANVIL Server from any working directory: python server/run_api.py"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from anvil.api import main  # noqa: E402

if __name__ == "__main__":
    main()
