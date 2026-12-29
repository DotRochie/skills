"""The pantry command line."""

import argparse
import sys

from pantry import store


def add(args, path):
    """Add an item, or top up its quantity if it is already there."""
    if args.quantity < 1:
        print("pantry: quantity must be at least 1", file=sys.stderr)
        return 2
    items = store.load(path)
    for item in items:
        if item["name"] == args.name:
            item["quantity"] += args.quantity
            break
    else:
        items.append({"name": args.name, "quantity": args.quantity})
    store.save(path, items)
    return 0


def list_items(args, path):
    """Print every item with its quantity."""
    for item in store.load(path):
        print(f"{item['name']} x{item['quantity']}")
    return 0


def main(argv, path="pantry.json"):
    """Run one pantry command and return its exit status."""
    parser = argparse.ArgumentParser(prog="pantry")
    commands = parser.add_subparsers(required=True)

    add_parser = commands.add_parser("add")
    add_parser.add_argument("name")
    add_parser.add_argument("quantity", type=int)
    add_parser.set_defaults(run=add)

    list_parser = commands.add_parser("list")
    list_parser.set_defaults(run=list_items)

    args = parser.parse_args(argv)
    return args.run(args, path)
