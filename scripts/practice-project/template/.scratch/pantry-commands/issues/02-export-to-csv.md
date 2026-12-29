# 02: Export to CSV

**What to build:** `export` writes every item to a CSV file in the current directory, so the pantry can be opened in a spreadsheet. The name of the file is left to whoever builds this.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] The file has a header row, `name,quantity`, then one row per item in pantry order
- [ ] Item names that contain a comma survive the round trip
- [ ] Exporting again replaces the file
