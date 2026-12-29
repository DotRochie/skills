# Coding standards

- Every command is listed in the `README.md` command table, in alphabetical order.
- Every user-visible change adds a line to `CHANGELOG.md` under **Unreleased**.
- Errors go to stderr, start with `pantry: `, and exit with status 2.
- Every function in `pantry/` has a one-line docstring that starts with a verb.
