import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from pantry.cli import main


class PantryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "pantry.json"

    def run_pantry(self, *argv):
        """Return a command's exit status, stdout and stderr."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = main(list(argv), self.path)
        return status, out.getvalue(), err.getvalue()

    def test_added_items_are_listed(self):
        self.run_pantry("add", "rice", "2")
        self.run_pantry("add", "milk", "1")
        self.assertEqual(self.run_pantry("list"), (0, "rice x2\nmilk x1\n", ""))

    def test_adding_an_item_again_tops_it_up(self):
        self.run_pantry("add", "rice", "2")
        self.run_pantry("add", "rice", "3")
        self.assertEqual(self.run_pantry("list"), (0, "rice x5\n", ""))

    def test_a_quantity_below_one_is_refused(self):
        self.assertEqual(
            self.run_pantry("add", "rice", "0"),
            (2, "", "pantry: quantity must be at least 1\n"),
        )

    def test_the_pantry_file_holds_only_names_and_quantities(self):
        self.run_pantry("add", "rice", "2")
        self.assertEqual(
            json.loads(self.path.read_text()), [{"name": "rice", "quantity": 2}]
        )


if __name__ == "__main__":
    unittest.main()
