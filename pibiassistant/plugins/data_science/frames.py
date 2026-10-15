"""Shared pandas helpers for the data science tools."""

import math
from typing import Any


def clean_number(value: Any) -> Any:
    """NaN/inf are not valid JSON; report them as null."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value
