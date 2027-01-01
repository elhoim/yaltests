"""Tests for the libfsext fsextinfo stat (-E or -F) output parser."""

import io
import json
import unittest

from libfsext import fsextinfo

from tests import test_lib


class FsExtInfoOutputParserTest(test_lib.BaseTestCase):
    """Tests for the libfsext fsextinfo stat output parser."""

    # pylint: disable=protected-access

    def test_parse_with_ext2(self):
        """Tests the parse function with ext2 fsextinfo stat output."""
        test_file = self._get_test_file_path(["mke2fs-1.47.0", "fsextinfo.ext2.22.txt"])
        self._skip_if_path_not_exists(test_file)

        with open(test_file, encoding="utf-8") as file_object:
            result = fsextinfo.FsExtInfoOutputParser().parse(file_object)

        expected_result = {
            "access_time": "2026-05-20T17:44:28.893595285Z",
            "change_time": "2026-05-20T17:44:28.894595276Z",
            "creation_time": "2026-05-20T17:44:28.893595285Z",
            "deletion_time": None,
            "file_mode": 0o100644,
            "group_identifier": 0,
            "inode_number": 22,
            "metadata": {"version": "20260626"},
            "modification_time": "2026-05-20T17:44:28.893595285Z",
            "number_of_links": 1,
            "size": 0,
            "user_identifier": 0,
        }
        self.assertEqual(result, expected_result)

    def test_parse_with_ext4(self):
        """Tests the parse function with ext4 fsextinfo stat output."""
        test_file = self._get_test_file_path(["mke2fs-1.47.0", "fsextinfo.ext4.22.txt"])
        self._skip_if_path_not_exists(test_file)

        with open(test_file, encoding="utf-8") as file_object:
            result = fsextinfo.FsExtInfoOutputParser().parse(file_object)

        expected_result = {
            "access_time": "2026-05-20T17:44:31.251573649Z",
            "change_time": "2026-05-20T17:44:31.252573640Z",
            "creation_time": "2026-05-20T17:44:31.251573649Z",
            "deletion_time": None,
            "file_mode": 0o100644,
            "group_identifier": 0,
            "inode_number": 22,
            "metadata": {"version": "20260626"},
            "modification_time": "2026-05-20T17:44:31.251573649Z",
            "number_of_links": 1,
            "size": 0,
            "user_identifier": 0,
        }
        self.assertEqual(result, expected_result)

    def test_parse_date_time(self):
        """Tests the _parse_date_time function."""
        parser = fsextinfo.FsExtInfoOutputParser()

        self.assertIsNone(parser._parse_date_time("Not set (0)"))
        self.assertEqual(
            parser._parse_date_time("May 20, 2026 17:44:28 UTC"),
            "2026-05-20T17:44:28Z",
        )
        self.assertEqual(
            parser._parse_date_time("May 20, 2026 17:44:28.893595285 UTC"),
            "2026-05-20T17:44:28.893595285Z",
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
        parser = fsextinfo.FsExtInfoOutputParser()

        self.assertEqual(parser._parse_decimal("1000"), 1000)

        with self.assertRaises(RuntimeError):
            parser._parse_decimal("bogus")

    def test_parse_file_mode(self):
        """Tests the _parse_file_mode function."""
        parser = fsextinfo.FsExtInfoOutputParser()

        self.assertEqual(parser._parse_file_mode("-rw-r--r-- (0100644)"), 0o100644)

        with self.assertRaises(RuntimeError):
            parser._parse_file_mode("-rw-r--r-- (bogus)")

    def test_parse_header(self):
        """Tests the _parse_header function."""
        parser = fsextinfo.FsExtInfoOutputParser()

        result = {}
        parser._parse_header(["fsextinfo 20260101\n", "\n"], result)
        self.assertEqual(result, {"metadata": {"version": "20260101"}})

        # Too short, another program, no empty line and an unsupported version.
        for lines in (
            ["fsextinfo 20260101\n"],
            ["bogus 20260101\n", "\n"],
            ["fsextinfo 20260101\n", "bogus\n"],
            ["fsextinfo bogus\n", "\n"],
        ):
            result = {}
            with self.assertRaises(RuntimeError):
                parser._parse_header(lines, result)

            self.assertEqual(result, {})

    def test_parse_errors(self):
        """Tests the parse function with unsupported inputs."""
        parser = fsextinfo.FsExtInfoOutputParser()

        # No output, no file entry section and a line without a separator.
        for output in (
            "",
            "fsextinfo 20260101\n\nBogus:\n",
            "fsextinfo 20260101\n\nFile entry:\n\tbogus\n",
        ):
            with self.assertRaises(RuntimeError):
                parser.parse(io.StringIO(output))

    def test_main(self):
        """Tests running the script with output on stdin."""
        input_data = "fsextinfo 20260101\n\nFile entry:\n\tSize\t: 8\n"

        exit_code, output = test_lib.run_script(
            ["libfsext", "fsextinfo.py"], input_data=input_data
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
