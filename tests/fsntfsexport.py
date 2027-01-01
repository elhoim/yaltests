"""Tests for the libfsntfs fsntfsexport file content export script."""

import unittest

from tests import test_lib


class FsNtfsExportTest(test_lib.ExportScriptTestCase):
    """Tests for the libfsntfs fsntfsexport script."""

    _SCRIPT_PATH_SEGMENTS = ["libfsntfs", "fsntfsexport.py"]
    _VOLUME_MODULE_NAME = "pyfsntfs"

    def test_main(self):
        """Tests the Main function."""
        self._check_export("fsntfsexport-42.bin")

    def test_main_without_source(self):
        """Tests the Main function without a source."""
        volume = test_lib.TestVolume(None)

        exit_code, output = self._run_script([], volume)

        self.assertEqual(exit_code, 1)
        self.assertIn("Source value is missing.\n", output)
        self.assertIn("SOURCE", output)
        self.assertEqual(volume.calls, [])

    def test_main_without_mft_entry(self):
        """Tests the Main function without an MFT entry."""
        volume = test_lib.TestVolume(None)

        exit_code, output = self._run_script(["image.raw"], volume)

        self.assertEqual(exit_code, 1)
        self.assertIn("MFT entry value is missing.\n", output)
        self.assertEqual(volume.calls, [])


if __name__ == "__main__":
    unittest.main()
