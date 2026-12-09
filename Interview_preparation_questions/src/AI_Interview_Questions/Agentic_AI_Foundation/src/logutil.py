"""Shared logger so you can follow the agent flow in the console / IntelliJ Run panel."""

from __future__ import annotations

import logging
import sys

_CONFIGURED = False


def get_logger(name: str = "agentic") -> logging.Logger:
    global _CONFIGURED
    if not _CONFIGURED:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)-7s | %(message)s",
            datefmt="%H:%M:%S",
            stream=sys.stdout,
            force=True,
        )
        _CONFIGURED = True
    return logging.getLogger(name)
