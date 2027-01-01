"""Tests for the libfshfs fshfsexport file content export script."""

import unittest

from tests import test_lib


class FsHfsExportTest(test_lib.ExportScriptTestCase):
    """Tests for the libfshfs fshfsexport script."""

    _SCRIPT_PATH_SEGMENTS = ["libfshfs", "fshfsexport.py"]
    _VOLUME_MODULE_NAME = "pyfshfs"

    def test_main(self):
        """Tests the Main function."""
        self._check_export("fshfsexport-42.bin")

    def test_main_without_source(self):
        """Tests the Main function without a source."""
        volume = test_lib.TestVolume(None)

        exit_code, output = self._run_script([], volume)

        self.assertEqual(exit_code, 1)
        self.assertIn("Source value is missing.\n", output)
        self.assertIn("SOURCE", output)
        self.assertEqual(volume.calls, [])

    def test_main_without_cnid(self):
        """Tests the Main function without a CNID."""
        volume = test_lib.TestVolume(None)

        exit_code, output = self._run_script(["image.raw"], volume)

        self.assertEqual(exit_code, 1)
        self.assertNotIn("Source value is missing.", output)
        self.assertIn("value is missing.\n", output)
        self.assertIn("CNID", output)
        self.assertEqual(volume.calls, [])


if __name__ == "__main__":
    unittest.main()
