"""NEXUS-107R1 cold examination adapter."""

from pathlib import Path

import exam107 as _base
import train107r1 as _train
from model107 import evaluate


def examine(release, core, base, lexical, family, head, folder, fit_path, prepared, emit):
    return _base.examine(release, core, base, lexical, family, head, folder,
                         fit_path, prepared, emit)
