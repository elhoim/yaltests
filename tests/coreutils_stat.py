"""Tests for the coreutils stat output parser."""

import io
import json
import unittest

# Note stat we cannot use stat given Python already has a module named stat
from coreutils import coreutils_stat

from tests import test_lib


class StatOutputParserTest(test_lib.BaseTestCase):
    """Tests for the coreutils stat output parser."""

    # pylint: disable=protected-access

    def test_parse_with_ext2_inode256(self):
        """Tests the parse function with ext2 coreutils stat output."""
        test_file = self._get_test_file_path(["mke2fs-1.47.0", "stat.ext2.22.txt"])
        self._skip_if_path_not_exists(test_file)

        with open(test_file, encoding="utf-8") as file_object:
            result = coreutils_stat.StatOutputParser().parse(file_object)

        expected_result = {
            "access_time": "2026-07-18T16:46:27.822277576Z",
            "change_time": "2026-07-18T16:46:27.823277583Z",
            "creation_time": "2026-07-18T16:46:27.822277576Z",
            "file_mode": 0o100644,
            "group_identifier": 0,
            "inode_number": 22,
            "modification_time": "2026-07-18T16:46:27.822277576Z",
            "number_of_blocks": 0,
            "number_of_links": 1,
            "path": "p1/testdir1/xattr1",
            "size": 0,
            "user_identifier": 0,
        }
        self.assertEqual(result, expected_result)

    def test_parse_date_time(self):
        """Tests the _parse_date_time function."""
        parser = coreutils_stat.StatOutputParser()

        self.assertIsNone(parser._parse_date_time("-"))
        self.assertEqual(
            parser._parse_date_time("2026-07-18 16:46:27.822277576 +0000"),
            "2026-07-18T16:46:27.822277576Z",
        )

        # Too short, not in UTC and an invalid month.
        for value in (
            "2026-07-18 16:46:27 +0000",
            "2026-07-18 16:46:27.822277576 +0100",
            "2026-99-18 16:46:27.822277576 +0000",
        ):
            with self.assertRaises(RuntimeError):
                parser._parse_date_time(value)

    def test_parse_hexadecimal(self):
        """Tests the _parse_hexadecimal function."""
        parser = coreutils_stat.StatOutputParser()

        self.assertEqual(parser._parse_hexadecimal("0x81a4"), 0o100644)

        with self.assertRaises(RuntimeError):
            parser._parse_hexadecimal("bogus")

    def test_parse_with_empty_output(self):
        """Tests the parse function without output."""
        parser = coreutils_stat.StatOutputParser()

        with self.assertRaises(RuntimeError):
            parser.parse(io.StringIO(""))

    def test_main(self):
        """Tests running the script with output on stdin."""
        input_data = json.dumps(
            {
                "access_time": "2026-07-18 16:46:27.822277576 +0000",
                "file_mode": "0x81a4",
                "size": 8,
            }
        )

        exit_code, output = test_lib.run_script(
            ["coreutils", "coreutils_stat.py"], input_data=input_data
        )

        self.assertIsNone(exit_code)
        self.assertEqual(
            json.loads(output),
            {
                "access_time": "2026-07-18T16:46:27.822277576Z",
                "file_mode": 0o100644,
                "size": 8,
            },
        )


if __name__ == "__main__":
    unittest.main()
