"""Tests for the libfshfs fshfsinfo stat (-E or -F) output parser."""

import io
import json
import unittest

from libfshfs import fshfsinfo

from tests import test_lib


class FsHfsInfoOutputParserTest(test_lib.BaseTestCase):
    """Tests for the libfshfs fshfsinfo stat output parser."""

    # pylint: disable=protected-access

    def test_parse(self):
        """Tests the parse function with fshfsinfo stat output."""
        test_file = self._get_test_file_path(
            ["macos-15.7.4", "fshfsinfo.hfsplus.35.txt"]
        )
        self._skip_if_path_not_exists(test_file)

        with open(test_file, encoding="utf-8") as file_object:
            result = fshfsinfo.FsHfsInfoOutputParser().parse(file_object)

        expected_result = {
            "access_time": "2026-05-21T01:51:16Z",
            "added_time": "2026-05-21T01:51:16Z",
            "change_time": "2026-05-21T01:51:16Z",
            "creation_time": "2026-05-21T01:51:16Z",
            "backup_time": None,
            "file_mode": 0o100644,
            "group_identifier": 20,
            "inode_number": 35,
            "metadata": {"version": "20260626"},
            "modification_time": "2026-05-21T01:51:16Z",
            "name": "xattr1",
            "number_of_links": 1,
            "parent_identifier": 21,
            "size": 0,
            "user_identifier": 501,
        }
        self.assertEqual(result, expected_result)

    def test_parse_date_time(self):
        """Tests the _parse_date_time function."""
        parser = fshfsinfo.FsHfsInfoOutputParser()

        self.assertIsNone(parser._parse_date_time("Not set (0)"))
        self.assertEqual(
            parser._parse_date_time("May 20, 2026 17:44:28 UTC"),
            "2026-05-20T17:44:28Z",
        )

        for value in (
            "May 20, 2026 17:44:28",
            "May 20, 2026 17:44:28 CET",
            "Bog 20, 2026 17:44:28 UTC",
        ):
            with self.assertRaises(RuntimeError):
                parser._parse_date_time(value)

    def test_parse_decimal(self):
        """Tests the _parse_decimal function."""
        parser = fshfsinfo.FsHfsInfoOutputParser()

        self.assertEqual(parser._parse_decimal("1000"), 1000)

        with self.assertRaises(RuntimeError):
            parser._parse_decimal("bogus")

    def test_parse_file_mode(self):
        """Tests the _parse_file_mode function."""
        parser = fshfsinfo.FsHfsInfoOutputParser()

        self.assertEqual(parser._parse_file_mode("-rw-r--r-- (0100644)"), 0o100644)

        with self.assertRaises(RuntimeError):
            parser._parse_file_mode("-rw-r--r-- (bogus)")

    def test_parse_header(self):
        """Tests the _parse_header function."""
        parser = fshfsinfo.FsHfsInfoOutputParser()

        result = {}
        parser._parse_header(["fshfsinfo 20260101\n", "\n"], result)
        self.assertEqual(result, {"metadata": {"version": "20260101"}})

        # Too short, another program, no empty line and an unsupported version.
        for lines in (
            ["fshfsinfo 20260101\n"],
            ["bogus 20260101\n", "\n"],
            ["fshfsinfo 20260101\n", "bogus\n"],
            ["fshfsinfo bogus\n", "\n"],
        ):
            result = {}
            with self.assertRaises(RuntimeError):
                parser._parse_header(lines, result)

            self.assertEqual(result, {})

    def test_parse_errors(self):
        """Tests the parse function with unsupported inputs."""
        parser = fshfsinfo.FsHfsInfoOutputParser()

        # No output, no file entry section and a line without a separator.
        for output in (
            "",
            "fshfsinfo 20260101\n\nBogus:\n",
            "fshfsinfo 20260101\n\nFile entry:\n\tbogus\n",
        ):
            with self.assertRaises(RuntimeError):
                parser.parse(io.StringIO(output))

    def test_main(self):
        """Tests running the script with output on stdin."""
        input_data = "fshfsinfo 20260101\n\nFile entry:\n\tSize\t: 8\n"

        exit_code, output = test_lib.run_script(
            ["libfshfs", "fshfsinfo.py"], input_data=input_data
        )

        self.assertIsNone(exit_code)
        self.assertEqual(
            json.loads(output),
            {
                "metadata": {"version": "20260101"},
                "size": 8,
            },
        )


if __name__ == "__main__":
    unittest.main()
