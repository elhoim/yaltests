"""Tests for the CLI tool stat reference file writer."""

import json
import os
import tempfile
import typing
import unittest

from tests import test_lib


class CliToolStatWriterTest(test_lib.BaseTestCase):
    """Tests for the CLI tool stat reference file writer."""

    def _run_script(self, arguments, input_data=""):
        """Runs the stat writer script.

        Args:
          arguments (list[str]): command line arguments.
          input_data (Optional[str]): data to provide on stdin.

        Returns:
          tuple[int, str]: exit code and the data written to stdout.
        """
        # The script uses IO in an annotation without importing it, which Python
        # versions before 3.14 evaluate when the class is defined.
        return test_lib.run_script(
            ["scripts", "stat_writer.py"],
            arguments=arguments,
            input_data=input_data,
            init_globals={"IO": typing.IO},
        )

    def test_write_reference_file(self):
        """Tests writing a reference file with the get_reference_format function."""
        normalized_output = {
            "access_time": "2026-07-18T16:46:27Z",
            "change_time": "2026-07-18T16:46:28Z",
            "creation_time": None,
            "file_mode": 33188,
            "group_identifier": 20,
            "inode_number": 22,
            "modification_time": "2026-07-18T16:46:29Z",
            "name": "not a reference attribute",
            "number_of_links": 1,
            "path": "/testfile",
            "size": 8,
            "user_identifier": 501,
        }
        with tempfile.TemporaryDirectory() as temporary_directory:
            reference_path = os.path.join(temporary_directory, "reference.json")

            exit_code, output = self._run_script(
                [reference_path], input_data=json.dumps(normalized_output)
            )

            with open(reference_path, encoding="utf-8") as file_object:
                reference_data = file_object.read()

        self.assertEqual(exit_code, 0)
        self.assertEqual(output, "")

        expected_reference_data = (
            "{\n"
            '  "access_time": "2026-07-18T16:46:27Z",\n'
            '  "change_time": "2026-07-18T16:46:28Z",\n'
            '  "creation_time": null,\n'
            '  "file_mode": 33188,\n'
            '  "group_identifier": 20,\n'
            '  "inode_number": 22,\n'
            '  "modification_time": "2026-07-18T16:46:29Z",\n'
            '  "number_of_links": 1,\n'
            '  "size": 8,\n'
            '  "user_identifier": 501\n'
            "}\n"
        )
        self.assertEqual(reference_data, expected_reference_data)

    def test_write_reference_file_with_missing_attributes(self):
        """Tests writing a reference file without all reference attributes."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            reference_path = os.path.join(temporary_directory, "reference.json")

            exit_code, _ = self._run_script([reference_path], input_data='{"size": 8}')

            with open(reference_path, encoding="utf-8") as file_object:
                reference_data = file_object.read()

        self.assertEqual(exit_code, 0)
        self.assertEqual(reference_data, '{\n  "size": 8\n}\n')

    def test_without_reference_file(self):
        """Tests the script without a reference file argument."""
        exit_code, output = self._run_script([])

        self.assertEqual(exit_code, 1)
        self.assertIn("Reference file missing.\n", output)
        self.assertIn("PATH", output)


if __name__ == "__main__":
    unittest.main()
