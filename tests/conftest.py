# SPDX-License-Identifier: MIT
# -*- coding: utf-8 -*-
"""Pytest configuration: make the repository root importable.

This allows the tests to ``import synthSYL`` and ``import vlam`` whether
or not the repository has been installed with ``pip install -e .``.
"""

from __future__ import annotations

import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)
