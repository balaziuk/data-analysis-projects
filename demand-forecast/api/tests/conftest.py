"""Makes ``app`` (api/) and ``src`` (project root) importable when pytest runs from anywhere."""
import sys
from pathlib import Path

API_DIR = Path(__file__).resolve().parents[1]
for path in (API_DIR, API_DIR.parent):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
