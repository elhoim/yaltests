"""Tests for the Apple Unified Logging json comparison script."""

import json
import os
import tempfile
import unittest

from tests import test_lib


class CompareJsonTest(test_lib.BaseTestCase):
    """Tests for the Apple Unified Logging json comparison script."""

    _GREEN = "\x1b[0;32m"
    _RED = "\x1b[0;31m"
    _END = "\x1b[0m"

    def _compare(self, first_entries, second_entries):
        """Runs the script on 2 lists of log entries.

        Args:
          first_entries (list[dict[str, object]]): log entries of the first file.
          second_entries (list[dict[str, object]]): log entries of the second file.

        Returns:
          tuple[int, list[str]]: exit code and the lines written to stdout.
        """
        with tempfile.TemporaryDirectory() as temporary_directory:
            paths = []
            for name, entries in (
                ("first.json", first_entries),
                ("second.json", second_entries),
            ):
                path = os.path.join(temporary_directory, name)
                with open(path, "w", encoding="utf-8") as file_object:
                    json.dump(entries, file_object)
                paths.append(path)

            exit_code, output = test_lib.run_script(
                ["dtformats", "compare_json.py"], arguments=paths
            )

        return exit_code, output.splitlines()

    def test_main_with_equal_entries(self):
        """Tests the Main function with the same entries in a different order."""
        first_entry = {"timestamp": "2026-01-01 00:00:01", "message": "first"}
        second_entry = {"timestamp": "2026-01-01 00:00:02", "message": "second"}

        exit_code, lines = self._compare(
            [second_entry, first_entry], [first_entry, second_entry]
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual(lines, [])

        exit_code, lines = self._compare([], [])
        self.assertEqual(exit_code, 0)
        self.assertEqual(lines, [])

    def test_main_with_inserted_and_deleted_entries(self):
        """Tests the Main function with entries that are only in one file."""
        entries = [
            {"timestamp": "2", "message": "b"},
            {"timestamp": "1", "message": "c"},
            {"timestamp": None, "message": "d"},
            {"message": "a"},
        ]
        sorted_lines = [
            '{"message": "a"}',
            '{"timestamp": null, "message": "d"}',
            '{"timestamp": "1", "message": "c"}',
            '{"timestamp": "2", "message": "b"}',
        ]

        exit_code, lines = self._compare([], entries)
        self.assertEqual(exit_code, 0)
        expected_lines = [
            f"{self._GREEN:s}+ {line:s}{self._END:s}" for line in sorted_lines
        ]
        self.assertEqual(lines, expected_lines)

        exit_code, lines = self._compare(entries, [])
        self.assertEqual(exit_code, 0)
        expected_lines = [
            f"{self._RED:s}- {line:s}{self._END:s}" for line in sorted_lines
        ]
        self.assertEqual(lines, expected_lines)

    def test_main_with_replaced_entry(self):
        """Tests the Main function with an entry that differs."""
        exit_code, lines = self._compare(
            [{"timestamp": "1", "message": "abc"}],
            [{"timestamp": "1", "message": "abX"}],
        )

        self.assertEqual(exit_code, 0)
        prefix = '{"timestamp": "1", "message": "ab'
        expected_lines = [
            f'+ {prefix:s}{self._GREEN:s}X{self._END:s}"}}',
            f'- {prefix:s}{self._RED:s}c{self._END:s}"}}',
        ]
        self.assertEqual(lines, expected_lines)

    def test_main_without_paths(self):
        """Tests the Main function with missing path arguments."""
        exit_code, output = test_lib.run_script(["dtformats", "compare_json.py"])
        self.assertEqual(exit_code, 1)
        self.assertIn("First file missing.\n", output)

        exit_code, output = test_lib.run_script(
            ["dtformats", "compare_json.py"], arguments=["first.json"]
        )
        self.assertEqual(exit_code, 1)
        self.assertIn("Second file missing.\n", output)


if __name__ == "__main__":
    unittest.main()
