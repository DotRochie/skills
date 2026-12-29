# Pantry commands

**Status:** ready-for-agent

## Problem

The pantry can only be added to and listed. Finished items stay in it for good, and the list can't be opened in a spreadsheet.

## What to build

- `remove` takes an item out of the pantry.
- `export` writes the pantry to a CSV file.

## Testing decisions

- One seam, agreed with the user: a command's exit status, stdout, stderr and files, seen by calling `main`, as the tests do today.

## Out of scope

- Changing the pantry file format.

## Tickets

One file each, in `issues/`.
