"""Shared test case."""

import contextlib
import io
import os
import runpy
import sys
import tempfile
import types
import unittest

# The path to top of the yaltests source tree.
PROJECT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# The paths below are all derived from the project path directory.
# They are enumerated explicitly here so that they can be overwritten for
# compatibility with different build systems.
TEST_DATA_PATH = os.path.join(PROJECT_PATH, "test_data")


def run_script(path_segments, arguments=(), input_data="", init_globals=None):
    """Runs a script of the project as the main program.

    Args:
      path_segments (list[str]): path segments of the script inside the project.
      arguments (Optional[list[str]]): command line arguments.
      input_data (Optional[str]): data to provide on stdin.
      init_globals (Optional[dict[str, object]]): initial global variables of the
          script.

    Returns:
      tuple[int, str]: exit code, which is None if the script did not call exit,
          and the data written to stdout.
    """
    path = os.path.join(PROJECT_PATH, *path_segments)
    output = io.StringIO()
    exit_code = None

    original_argv = sys.argv
    original_stdin = sys.stdin
    sys.argv = [path, *arguments]
    sys.stdin = io.StringIO(input_data)
    try:
        with contextlib.redirect_stdout(output):
            runpy.run_path(path, init_globals=init_globals, run_name="__main__")
    except SystemExit as exception:
        exit_code = exception.code
    finally:
        sys.argv = original_argv
        sys.stdin = original_stdin

    return exit_code, output.getvalue()


class TestFileEntry:  # pylint: disable=too-few-public-methods
    """File entry stub of pyfsntfs and pyfshfs."""

    def __init__(self, data):
        """Initializes a file entry stub.

        Args:
          data (bytes): content of the file entry.
        """
        super().__init__()
        self._file_object = io.BytesIO(data)

    def read(self, size):
        """Reads data.

        Args:
          size (int): maximum number of bytes to read.

        Returns:
          bytes: data, which is empty at the end of the data.
        """
        # Return less data than requested so that multiple reads are needed.
        return self._file_object.read(min(size, 4))


class TestVolume:
    """Volume stub of pyfsntfs and pyfshfs.

    Attributes:
      calls (list[tuple[str, object]]): names and arguments of the called methods.
      file_entry (TestFileEntry): file entry returned by get_file_entry.
    """

    def __init__(self, file_entry):
        """Initializes a volume stub.

        Args:
          file_entry (TestFileEntry): file entry returned by get_file_entry.
        """
        super().__init__()
        self.calls = []
        self.file_entry = file_entry

    def close(self):
        """Closes the volume."""
        self.calls.append(("close", None))

    def get_file_entry(self, identifier):
        """Retrieves a file entry.

        Args:
          identifier (int): file entry identifier.

        Returns:
          TestFileEntry: file entry.
        """
        self.calls.append(("get_file_entry", identifier))
        return self.file_entry

    def open_file_object(self, file_object):
        """Opens the volume.

        Args:
          file_object (object): file-like object.
        """
        self.calls.append(("open_file_object", file_object))


@contextlib.contextmanager
def export_modules(volume_module_name, volume):
    """Provides stubs of dfVFS and of a libyal Python binding.

    The path specification factory stub returns a tuple of the type indicator, the
    keyword arguments and, if opened, the resolver stub returns ("file object",
    path specification).

    Args:
      volume_module_name (str): name of the Python binding, such as "pyfsntfs".
      volume (TestVolume): volume returned by the volume function of the binding.

    Yields:
      None: while the stubs are in sys.modules.
    """
    names = [
        "dfvfs",
        "dfvfs.lib",
        "dfvfs.lib.definitions",
        "dfvfs.path",
        "dfvfs.path.factory",
        "dfvfs.resolver",
        "dfvfs.resolver.resolver",
        volume_module_name,
    ]
    modules = {name: types.ModuleType(name) for name in names}
    for name, module in modules.items():
        parent_name, _, attribute_name = name.rpartition(".")
        if parent_name:
            setattr(modules[parent_name], attribute_name, module)

    definitions = modules["dfvfs.lib.definitions"]
    definitions.TYPE_INDICATOR_DATA_RANGE = "DATA_RANGE"
    definitions.TYPE_INDICATOR_OS = "OS"

    modules["dfvfs.path.factory"].Factory = types.SimpleNamespace(
        NewPathSpec=lambda type_indicator, **kwargs: (type_indicator, kwargs)
    )
    modules["dfvfs.resolver.resolver"].Resolver = types.SimpleNamespace(
        OpenFileObject=lambda path_spec: ("file object", path_spec)
    )
    modules[volume_module_name].volume = lambda: volume

    original_modules = {name: sys.modules.get(name) for name in names}
    sys.modules.update(modules)
    try:
        yield
    finally:
        for name, module in original_modules.items():
            if module is None:
                del sys.modules[name]
            else:
                sys.modules[name] = module


class BaseTestCase(unittest.TestCase):
    """The base test case."""

    # Show full diff results, part of TestCase so does not follow our naming
    # conventions.
    maxDiff = None

    def _get_test_file_path(self, path_segments):
        """Retrieves the path of a test file in the test data directory.

        Args:
          path_segments (list[str]): path segments inside the test data directory.

        Returns:
          str: path of the test file.
        """
        # Note that we need to pass the individual path segments to os.path.join
        # and not a list.
        return os.path.join(TEST_DATA_PATH, *path_segments)

    def _skip_if_path_not_exists(self, path):
        """Skips the test if the path does not exist.

        Args:
          path (str): path of a test file.

        Raises:
          SkipTest: if the path does not exist and the test should be skipped.
        """
        if not os.path.exists(path):
            filename = os.path.basename(path)
            raise unittest.SkipTest(f"missing test file: {filename:s}")


class ExportScriptTestCase(BaseTestCase):
    """Shared functionality of the tests of the file content export scripts."""

    # Path segments of the script inside the project.
    _SCRIPT_PATH_SEGMENTS = []

    # Name of the Python binding used by the script.
    _VOLUME_MODULE_NAME = ""

    def _run_script(self, arguments, volume):
        """Runs the script with stubs of dfVFS and the Python binding.

        Args:
          arguments (list[str]): command line arguments.
          volume (TestVolume): volume stub.

        Returns:
          tuple[int, str]: exit code and the data written to stdout.
        """
        with export_modules(self._VOLUME_MODULE_NAME, volume):
            return run_script(self._SCRIPT_PATH_SEGMENTS, arguments=arguments)

    def _check_export(self, output_filename):
        """Checks the export of the content of file entry 42.

        Args:
          output_filename (str): name of the file the script should write.
        """
        volume = TestVolume(TestFileEntry(b"file content"))

        with tempfile.TemporaryDirectory() as temporary_directory:
            source_path = os.path.join(temporary_directory, "image.raw")
            with open(source_path, "wb") as file_object:
                file_object.write(b"\x00" * 2048)

            # The script writes the output file in the current directory.
            current_directory = os.getcwd()
            os.chdir(temporary_directory)
            try:
                exit_code, output = self._run_script(
                    ["--offset", "512", source_path, "42"], volume
                )
            finally:
                os.chdir(current_directory)

            output_path = os.path.join(temporary_directory, output_filename)
            with open(output_path, "rb") as file_object:
                exported_data = file_object.read()

        self.assertEqual(exit_code, 0)
        self.assertEqual(output, "")
        self.assertEqual(exported_data, b"file content")

        expected_path_spec = (
            "DATA_RANGE",
            {
                "parent": ("OS", {"location": source_path}),
                "range_offset": 512,
                "range_size": 1536,
            },
        )
        expected_calls = [
            ("open_file_object", ("file object", expected_path_spec)),
            ("get_file_entry", 42),
            ("close", None),
        ]
        self.assertEqual(volume.calls, expected_calls)
