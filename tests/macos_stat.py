"""Tests for the Mac OS stat output parser."""

import io
import json
import unittest

# Note stat we cannot use stat given Python already has a module named stat
from macos import macos_stat

from tests import test_lib


class StatOutputParserTest(test_lib.BaseTestCase):
    """Tests for the Mac OS stat output parser."""

    # pylint: disable=protected-access

    def test_parse(self):
        """Tests the parse function with HFS+ Mac OS stat output."""
        test_file = self._get_test_file_path(["macos-15.7.4", "stat.hfsplus.35.txt"])
        self._skip_if_path_not_exists(test_file)

        with open(test_file, encoding="utf-8") as file_object:
            result = macos_stat.StatOutputParser().parse(file_object)

        expected_result = {
            "access_time": "2026-05-21T01:51:16.000000000Z",
            "change_time": "2026-05-21T01:51:16.000000000Z",
            "creation_time": "2026-05-21T01:51:16.000000000Z",
            "file_mode": 0o100755,
            "group_identifier": 20,
            "inode_number": 35,
            "modification_time": "2026-05-21T01:51:16.000000000Z",
            "number_of_blocks": 0,
            "number_of_links": 1,
            "path": "/tmp/clitooltester/TestVolume/testdir1/xattr1",
            "size": 0,
            "user_identifier": 501,
        }
        self.assertEqual(result, expected_result)

    def test_parse_date_time(self):
        """Tests the _parse_date_time function."""
        parser = macos_stat.StatOutputParser()

        self.assertIsNone(parser._parse_date_time("-"))
        self.assertEqual(
            parser._parse_date_time("1779328276.000000005"),
            "2026-05-21T01:51:16.000000005Z",
        )

        for value in ("1779328276", "bogus.000000000", "1779328276.bogus"):
            with self.assertRaises(RuntimeError):
                parser._parse_date_time(value)

    def test_parse_hexadecimal(self):
        """Tests the _parse_hexadecimal function."""
        parser = macos_stat.StatOutputParser()

        self.assertEqual(parser._parse_hexadecimal("0x81a4"), 0o100644)

        with self.assertRaises(RuntimeError):
            parser._parse_hexadecimal("bogus")

    def test_parse_with_empty_output(self):
        """Tests the parse function without output."""
        parser = macos_stat.StatOutputParser()

        with self.assertRaises(RuntimeError):
            parser.parse(io.StringIO(""))

    def test_main(self):
        """Tests running the script with output on stdin."""
        input_data = json.dumps(
            {"access_time": "1779328276.000000005", "file_mode": "0x81a4", "size": 8}
        )

        exit_code, output = test_lib.run_script(
            ["macos", "macos_stat.py"], input_data=input_data
        )

        self.assertIsNone(exit_code)
        self.assertEqual(
            json.loads(output),
            {
                "access_time": "2026-05-21T01:51:16.000000005Z",
                "file_mode": 0o100644,
                "size": 8,
            },
        )


if __name__ == "__main__":
    unittest.main()
