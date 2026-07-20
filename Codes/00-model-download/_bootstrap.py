"""Make model-download scripts runnable from the project root or their own folder."""

from __future__ import annotations

import sys
from pathlib import Path


def add_project_root_to_path() -> Path:
    project_root = Path(__file__).resolve().parents[1]
    root_str = str(project_root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    return project_root
