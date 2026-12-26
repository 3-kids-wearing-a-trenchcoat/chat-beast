"""What ChatBeast.exe runs."""

import os
import sys

from chat_beast.installed import main

# Without a console there's nowhere to print, which some libraries don't expect.
sys.stdout = sys.stdout or open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
sys.stderr = sys.stderr or open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115

sys.exit(main())
