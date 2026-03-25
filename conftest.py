"""Root conftest — ensure src/ is on sys.path for editable installs on paths with spaces."""

import sys
from pathlib import Path

_src = str(Path(__file__).resolve().parent / "src")
if _src not in sys.path:
    sys.path.insert(0, _src)
