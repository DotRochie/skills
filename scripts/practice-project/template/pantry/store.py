"""Reads and writes the pantry file."""

import json
from pathlib import Path


def load(path):
    """Return the saved items, or an empty list if there is no pantry file."""
    path = Path(path)
    return json.loads(path.read_text()) if path.exists() else []


def save(path, items):
    """Write the items to the pantry file in the format set by ADR 0001."""
    rows = [{"name": item["name"], "quantity": item["quantity"]} for item in items]
    Path(path).write_text(json.dumps(rows, indent=2) + "\n")
