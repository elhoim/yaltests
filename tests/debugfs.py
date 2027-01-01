"""Tests for the debugfs stat output parser."""

import io
import json
import unittest

from e2fsprogs import debugfs

from tests import test_lib


class DebugfsStatOutputParserTest(test_lib.BaseTestCase):
    """Tests for the debugfs stat output parser."""

    # pylint: disable=protected-access

    def test_parse_with_ext2_inode128(self):
        """Tests the parse function with ext2 debugfs stat output."""
        test_file = self._get_test_file_path(["mke2fs-1.45.5", "debugfs.ext2.22.txt"])
        self._skip_if_path_not_exists(test_file)

        with open(test_file, encoding="utf-8") as file_object:
            result = debugfs.DebugfsStatOutputParser().parse(file_object)

        expected_result = {
            "access_time": "2026-07-18T16:46:16Z",
            "change_time": "2026-07-18T16:46:16Z",
            "file_mode": 0o100644,
            "file_acl": 513,
            "flags": 0x0,
            "group_identifier": 0,
            "inode_number": 22,
            "modification_time": "2026-07-18T16:46:16Z",
            "nfs_generation_number": 813359984,
            "number_of_blocks": 8,
            "number_of_links": 1,
            "size": 0,
            "user_identifier": 0,
            "version": "0x00000003",
        }
        self.assertEqual(result, expected_result)

    def test_parse_with_ext2_inode256(self):
        """Tests the parse function with ext2 debugfs stat output."""
        test_file = self._get_test_file_path(["mke2fs-1.47.0", "debugfs.ext2.22.txt"])
        self._skip_if_path_not_exists(test_file)

        with open(test_file, encoding="utf-8") as file_object:
            result = debugfs.DebugfsStatOutputParser().parse(file_object)

        expected_result = {
            "access_time": "2026-07-18T16:46:27.822277576Z",
            "change_time": "2026-07-18T16:46:27.823277583Z",
            "creation_time": "2026-07-18T16:46:27.822277576Z",
            "file_mode": 0o100644,
            "file_acl": 0,
            "flags": 0x0,
            "group_identifier": 0,
            "inode_number": 22,
            "modification_time": "2026-07-18T16:46:27.822277576Z",
            "nfs_generation_number": 3585206153,
            "number_of_blocks": 0,
            "number_of_links": 1,
            "project_identifier": 0,
            "size": 0,
            "user_identifier": 0,
            "version": "0x00000000:00000003",
        }
        self.assertEqual(result, expected_result)

    def test_parse_with_ext4(self):
        """Tests the parse function with ext4 debugfs stat output."""
        test_file = self._get_test_file_path(["mke2fs-1.47.0", "debugfs.ext4.22.txt"])
        self._skip_if_path_not_exists(test_file)

        with open(test_file, encoding="utf-8") as file_object:
            result = debugfs.DebugfsStatOutputParser().parse(file_object)

        expected_result = {
            "access_time": "2026-07-18T16:46:29.737290101Z",
            "change_time": "2026-07-18T16:46:29.738290108Z",
            "checksum": "0x9fd5c976",
            "creation_time": "2026-07-18T16:46:29.737290101Z",
            "file_acl": 0,
            "file_mode": 0o100644,
            "flags": 0x80000,
            "group_identifier": 0,
            "inode_number": 22,
            "modification_time": "2026-07-18T16:46:29.737290101Z",
            "nfs_generation_number": 2324136867,
            "number_of_blocks": 0,
            "number_of_links": 1,
            "project_identifier": 0,
            "size": 0,
            "user_identifier": 0,
            "version": "0x00000000:00000003",
        }
        self.assertEqual(result, expected_result)

    def test_parse_date_time(self):
        """Tests the _parse_date_time function."""
        parser = debugfs.DebugfsStatOutputParser()

        # The extra precision contains the number of nanoseconds shifted by 2.
        result = parser._parse_date_time(
            " 0x6a5bac53:c40bd720 -- Sat Jul 18 16:46:27 2026"
        )
        self.assertEqual(result, "2026-07-18T16:46:27.822277576Z")

        result = parser._parse_date_time(
            " 0x6a5bac53:00000014 -- Sat Jul 18 16:46:27 2026"
        )
        self.assertEqual(result, "2026-07-18T16:46:27.000000005Z")

        result = parser._parse_date_time(" 0x6a5bac53 -- Sat Jul 18 16:46:27 2026")
        self.assertEqual(result, "2026-07-18T16:46:27Z")

        with self.assertRaises(RuntimeError):
            parser._parse_date_time("0x6a5bac53 -- Sat Bogus 18 16:46:27 2026")

        with self.assertRaises(RuntimeError):
            parser._parse_date_time("0x6a5bac53:bogus -- Sat Jul 18 16:46:27 2026")

    def test_parse_decimal(self):
        """Tests the _parse_decimal function."""
        parser = debugfs.DebugfsStatOutputParser()

        self.assertEqual(parser._parse_decimal("1000"), 1000)

        with self.assertRaises(RuntimeError):
            parser._parse_decimal("0x10")

    def test_parse_file_mode(self):
        """Tests the _parse_file_mode function."""
        parser = debugfs.DebugfsStatOutputParser()

        expected_file_modes = {
            "block": 0o060644,
            "character": 0o020644,
            "directory": 0o040644,
            "FIFO": 0o010644,
            "regular": 0o100644,
            "symlink": 0o120644,
        }
        for file_type, expected_file_mode in expected_file_modes.items():
            result = parser._parse_file_mode(file_type, "0644")
            self.assertEqual(result, expected_file_mode)

        with self.assertRaises(RuntimeError):
            parser._parse_file_mode("regular", "0999")

        with self.assertRaises(RuntimeError):
            parser._parse_file_mode("bogus", "0644")

    def test_parse_hexadecimal(self):
        """Tests the _parse_hexadecimal function."""
        parser = debugfs.DebugfsStatOutputParser()

        self.assertEqual(parser._parse_hexadecimal("0x81a4"), 0o100644)

        with self.assertRaises(RuntimeError):
            parser._parse_hexadecimal("bogus")

    def test_parse_section_default(self):
        """Tests the _parse_section_default function."""
        parser = debugfs.DebugfsStatOutputParser()

        result = {}
        parser._parse_section_default(
            "Inode: 12   Type: character special    Mode:  0600   Flags: 0x10",
            result,
        )
        self.assertEqual(
            result, {"file_mode": 0o020600, "flags": 16, "inode_number": 12}
        )

        result = {}
        parser._parse_section_default(
            "Device major/minor number: 01:03 (hex 01:03)", result
        )
        parser._parse_section_default(
            "Fragment:  Address: 0    Number: 0    Size: 0", result
        )
        parser._parse_section_default("Size of extra inode fields: 32", result)
        self.assertEqual(result, {})

        with self.assertRaises(RuntimeError):
            parser._parse_section_default(
                "Fragment:  Address: 1    Number: 0    Size: 0", result
            )

        with self.assertRaises(RuntimeError):
            parser._parse_section_default("Bogus: 1", result)

        self.assertEqual(result, {})

    def test_parse_sections(self):
        """Tests the parse function with sections that are not extracted."""
        output = (
            "debugfs 1.47.0 (5-Feb-2023)\n"
            "Inode: 22\n"
            "Inode checksum: 0x9fd5c976\n"
            "Extended attributes:\n"
            '  user.myxattr (9) = "My 1st EA"\n'
            "EXTENTS:\n"
            "(0):1234\n"
            "BLOCKS:\n"
            "(0):5678\n"
        )
        parser = debugfs.DebugfsStatOutputParser()

        result = parser.parse(io.StringIO(output))

        self.assertEqual(result, {"checksum": "0x9fd5c976", "inode_number": 22})

    def test_parse_with_empty_output(self):
        """Tests the parse function without output."""
        parser = debugfs.DebugfsStatOutputParser()

        with self.assertRaises(RuntimeError):
            parser.parse(io.StringIO(""))

    def test_main(self):
        """Tests running the script with output on stdin."""
        input_data = "Inode: 22\nSize: 8\n"

        exit_code, output = test_lib.run_script(
            ["e2fsprogs", "debugfs.py"], input_data=input_data
        )

        self.assertIsNone(exit_code)
        self.assertEqual(json.loads(output), {"inode_number": 22, "size": 8})


if __name__ == "__main__":
    unittest.main()
