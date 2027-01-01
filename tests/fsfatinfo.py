"""Tests for the libfsfat fsfatinfo stat (-E or -F) output parser."""

import io
import json
import unittest

from libfsfat import fsfatinfo

from tests import test_lib


class FsFatInfoOutputParserTest(test_lib.BaseTestCase):
    """Tests for the libfsfat fsfatinfo stat output parser."""

    # pylint: disable=protected-access

    def test_parse(self):
        """Tests the parse function with fsfatinfo stat output."""
        test_file = self._get_test_file_path(
            ["mkfs.fat-4.2", "fsfatinfo.fat12.0x00006260.txt"],
        )
        self._skip_if_path_not_exists(test_file)

        with open(test_file, encoding="utf-8") as file_object:
            result = fsfatinfo.FsFatInfoOutputParser().parse(file_object)

        expected_result = {
            "access_time": "2026-08-19T00:00:00",
            "creation_time": "2026-08-19T04:49:36",
            "file_attribute_flags": 32,
            "identifier": 25184,
            "metadata": {"version": "20260717"},
            "modification_time": "2026-08-19T04:49:36",
            "name": "testfile1",
            "size": 8,
        }
        self.assertEqual(result, expected_result)

    def test_parse_date_time(self):
        """Tests the _parse_date_time function."""
        parser = fsfatinfo.FsFatInfoOutputParser()

        self.assertIsNone(parser._parse_date_time("Not set (0)"))
        self.assertEqual(
            parser._parse_date_time("May 20, 2026 17:44:28.00"),
            "2026-05-20T17:44:28",
        )
        self.assertEqual(
            parser._parse_date_time("May 20, 2026 17:44:28.893595285 UTC"),
            "2026-05-20T17:44:28.893595285",
        )

        for value in (
            "May 20, 2026 17:44:28",
            "Bog 20, 2026 17:44:28.00",
        ):
            with self.assertRaises(RuntimeError):
                parser._parse_date_time(value)

    def test_parse_decimal(self):
        """Tests the _parse_decimal function."""
        parser = fsfatinfo.FsFatInfoOutputParser()

        self.assertEqual(parser._parse_decimal("1000"), 1000)

        with self.assertRaises(RuntimeError):
            parser._parse_decimal("bogus")

    def test_parse_file_mode(self):
        """Tests the _parse_file_mode function."""
        parser = fsfatinfo.FsFatInfoOutputParser()

        self.assertEqual(parser._parse_file_mode("-rw-r--r-- (0100644)"), 0o100644)

        with self.assertRaises(RuntimeError):
            parser._parse_file_mode("-rw-r--r-- (bogus)")

    def test_parse_hexadecimal(self):
        """Tests the _parse_hexadecimal function."""
        parser = fsfatinfo.FsFatInfoOutputParser()

        self.assertEqual(parser._parse_hexadecimal("0x81a4"), 0o100644)

        with self.assertRaises(RuntimeError):
            parser._parse_hexadecimal("bogus")

    def test_parse_header(self):
        """Tests the _parse_header function."""
        parser = fsfatinfo.FsFatInfoOutputParser()

        result = {}
        parser._parse_header(["fsfatinfo 20260101\n", "\n"], result)
        self.assertEqual(result, {"metadata": {"version": "20260101"}})

        # Too short, another program, no empty line and an unsupported version.
        for lines in (
            ["fsfatinfo 20260101\n"],
            ["bogus 20260101\n", "\n"],
            ["fsfatinfo 20260101\n", "bogus\n"],
            ["fsfatinfo bogus\n", "\n"],
        ):
            result = {}
            with self.assertRaises(RuntimeError):
                parser._parse_header(lines, result)

            self.assertEqual(result, {})

    def test_parse_sections(self):
        """Tests the parse function with the file attribute flags section."""
        output = (
            "fsfatinfo 20260101\n"
            "\n"
            "File entry:\n"
            "\tIdentifier\t\t: 0x00006260\n"
            "\tFile attribute flags\t: 0x0020\n"
            "\t\tShould be archived (FILE_ATTRIBUTE_ARCHIVE)\n"
            "\n"
            "\tName\t\t: testfile1\n"
        )
        parser = fsfatinfo.FsFatInfoOutputParser()

        result = parser.parse(io.StringIO(output))

        expected_result = {
            "file_attribute_flags": 32,
            "name": "testfile1",
            "identifier": 25184,
            "metadata": {"version": "20260101"},
        }
        self.assertEqual(result, expected_result)

    def test_parse_errors(self):
        """Tests the parse function with unsupported inputs."""
        parser = fsfatinfo.FsFatInfoOutputParser()

        # No output, no file entry section and a line without a separator.
        for output in (
            "",
            "fsfatinfo 20260101\n\nBogus:\n",
            "fsfatinfo 20260101\n\nFile entry:\n\tbogus\n",
        ):
            with self.assertRaises(RuntimeError):
                parser.parse(io.StringIO(output))

    def test_main(self):
        """Tests running the script with output on stdin."""
        input_data = "fsfatinfo 20260101\n\nFile entry:\n\tSize\t: 8\n"

        exit_code, output = test_lib.run_script(
            ["libfsfat", "fsfatinfo.py"], input_data=input_data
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
