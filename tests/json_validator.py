"""Tests for the JSON normalized CLI tool output validator."""

import json
import io
import os
import tempfile
import unittest

from scripts import json_validator

from tests import test_lib


class ValidationRuleTest(test_lib.BaseTestCase):
    """Tests for the validation rule."""

    def test_from_dict(self):
        """Tests the from_dict function."""
        rule = json_validator.ValidationRule.from_dict(
            {
                "attributes": ["access_time"],
                "condition": "size == 0",
                "expected_granularity": "seconds",
                "expected_value": 1,
            }
        )
        self.assertEqual(rule.attributes, ["access_time"])
        self.assertEqual(rule.condition, "size == 0")
        self.assertEqual(rule.expected_granularity, "seconds")
        self.assertEqual(rule.expected_value, 1)

        rule = json_validator.ValidationRule.from_dict({})
        self.assertEqual(rule.attributes, [])
        self.assertIsNone(rule.condition)
        self.assertIsNone(rule.expected_granularity)
        self.assertIsNone(rule.expected_value)

    def test_matches(self):
        """Tests the matches function."""
        values = {"file_mode": 0o040755, "size": 10}

        rule = json_validator.ValidationRule(attributes=["size"])
        self.assertTrue(rule.matches("size", values))
        self.assertFalse(rule.matches("file_mode", values))

        expected_results = {
            "size == 10": True,
            "size == 9": False,
            "size != 9": True,
            "size != 10": False,
            "size < 11": True,
            "size < 10": False,
            "size <= 10": True,
            "size <= 9": False,
            "size > 9": True,
            "size > 10": False,
            "size >= 10": True,
            "size >= 11": False,
            "0 < size < 11": True,
            "10 < size < 20": False,
            "file_mode & 0x4000 != 0": True,
            "file_mode & 0x8000 != 0": False,
            # Missing attribute and unsupported operation.
            "bogus == 1": False,
            "size + 1 == 11": False,
        }
        for condition, expected_result in expected_results.items():
            rule = json_validator.ValidationRule(
                attributes=["size"], condition=condition
            )
            result = rule.matches("size", values)
            self.assertIs(result, expected_result, condition)

        rule = json_validator.ValidationRule(attributes=["size"], condition=1)
        self.assertFalse(rule.matches("size", values))


class CliToolOutputJsonValidatorTest(test_lib.BaseTestCase):
    """Tests for the JSON normalized CLI tool output validator."""

    # pylint: disable=protected-access

    def test_compare_date_time_value(self):
        """Tests the _compare_date_time_value function."""
        rules = []
        validator = json_validator.CliToolOutputJsonValidator(rules)

        result = validator._compare_date_time_value("2026-05-20", "2026-05-20")
        self.assertEqual(result, {})

        result = validator._compare_date_time_value("2026-05-99", "2026-05-20")
        expected_result = {
            "issue": "unable to parse reference value",
            "output_value": "2026-05-20",
            "reference_value": "2026-05-99",
        }
        self.assertEqual(result, expected_result)

        result = validator._compare_date_time_value(
            "2026-05-20T99:44:28.893595285Z", "2026-05-20T17:44:28.893595285Z"
        )
        expected_result = {
            "issue": "unable to parse reference value",
            "output_value": "2026-05-20T17:44:28.893595285Z",
            "reference_value": "2026-05-20T99:44:28.893595285Z",
        }
        self.assertEqual(result, expected_result)

        result = validator._compare_date_time_value("2026-05-20", "2026-05-99")
        expected_result = {
            "issue": "unable to parse output value",
            "output_value": "2026-05-99",
            "reference_value": "2026-05-20",
        }
        self.assertEqual(result, expected_result)

        result = validator._compare_date_time_value(
            "2026-05-20T17:44:28.893595285Z", "2026-05-20T99:44:28.893595285Z"
        )
        expected_result = {
            "issue": "unable to parse output value",
            "output_value": "2026-05-20T99:44:28.893595285Z",
            "reference_value": "2026-05-20T17:44:28.893595285Z",
        }
        self.assertEqual(result, expected_result)

        result = validator._compare_date_time_value(
            "2026-05-20T17:44:28.893595285Z", "2026-05-21T17:44:28.893595285Z"
        )
        expected_result = {
            "issue": "value mismatch",
            "output_value": "2026-05-21T17:44:28.893595285Z",
            "reference_value": "2026-05-20T17:44:28.893595285Z",
        }
        self.assertEqual(result, expected_result)

        result = validator._compare_date_time_value(
            "2026-05-20T17:44:28.893595285Z", "2026-05-20T17:44:28Z"
        )
        expected_result = {
            "issue": "value granularity mismatch",
            "output_value": "2026-05-20T17:44:28Z",
            "reference_value": "2026-05-20T17:44:28.893595285Z",
        }
        self.assertEqual(result, expected_result)

        result = validator._compare_date_time_value("2026-05-20", None)
        expected_result = {
            "issue": "value mismatch",
            "output_value": None,
            "reference_value": "2026-05-20",
        }
        self.assertEqual(result, expected_result)

    def test_convert_date_time_value(self):
        """Tests the _convert_date_time_value function."""
        rules = []
        validator = json_validator.CliToolOutputJsonValidator(rules)

        result = validator._convert_date_time_value(
            "2026-05-20T99:44:28.893595285", "seconds"
        )
        self.assertEqual(result, "2026-05-20T99:44:28")

        with self.assertRaises(RuntimeError):
            validator._convert_date_time_value(
                "2026-05-20T99:44:28.893595285Z", "bogus"
            )

    def test_is_date_time_value(self):
        """Tests the _is_date_time_value function."""
        rules = []
        validator = json_validator.CliToolOutputJsonValidator(rules)

        result = validator._is_date_time_value("2026-05-20")
        self.assertTrue(result)

        result = validator._is_date_time_value("2026-05-20T17:44:28Z")
        self.assertTrue(result)

        result = validator._is_date_time_value("2026-05-20T17:44:28.893595285Z")
        self.assertTrue(result)

        result = validator._is_date_time_value(20260520)
        self.assertFalse(result)

        result = validator._is_date_time_value("2026-05-20T17:44:28")
        self.assertFalse(result)

        result = validator._is_date_time_value("2026-05-20 17:44:28")
        self.assertFalse(result)

    def test_validate(self):
        """Tests the validate function."""
        test_file = self._get_test_file_path(
            ["mke2fs-1.47.0", "reference_ext2.23.json"]
        )
        self._skip_if_path_not_exists(test_file)

        rules = []
        validator = json_validator.CliToolOutputJsonValidator(rules)

        normalized_output = {
            "access_time": "2026-07-18T16:46:27.824277590Z",
            "change_time": "2026-07-18T16:46:27.825277596Z",
            "creation_time": "2026-07-18T16:46:27.824277590Z",
            "file_mode": 16877,
            "group_identifier": 0,
            "inode_number": 23,
            "modification_time": "2026-07-18T16:46:27.824277590Z",
            "number_of_links": 2,
            "size": 0,
            "user_identifier": 0,
        }
        file_object = io.BytesIO(json.dumps(normalized_output).encode("utf-8"))

        with open(test_file, encoding="utf-8") as reference_file_object:
            result = validator.validate(reference_file_object, file_object)

        expected_result = {
            "additional_attributes": [],
            "missing_attributes": [],
            "value_mismatches": {
                "size": {
                    "issue": "value mismatch",
                    "output_value": 0,
                    "reference_value": 4096,
                },
            },
        }
        self.assertEqual(result, expected_result)

        rules = [
            json_validator.ValidationRule.from_dict(
                {
                    "attributes": ["size"],
                    "condition": "file_mode & 0x4000 != 0",
                    "expected_value": 0,
                }
            )
        ]
        validator = json_validator.CliToolOutputJsonValidator(rules)

        file_object = io.BytesIO(json.dumps(normalized_output).encode("utf-8"))

        with open(test_file, encoding="utf-8") as reference_file_object:
            result = validator.validate(reference_file_object, file_object)

        expected_result = {
            "additional_attributes": [],
            "missing_attributes": [],
            "value_mismatches": {},
        }
        self.assertEqual(result, expected_result)

        test_file = self._get_test_file_path(
            ["mke2fs-1.47.0", "reference_ext2.22.json"]
        )
        self._skip_if_path_not_exists(test_file)

        rules = []
        validator = json_validator.CliToolOutputJsonValidator(rules)

        normalized_output = {
            "inode_number": 22,
            "allocated": True,
            "group": 0,
            "nfs_generation_number": 1803167177,
            "user_identifier": 0,
            "group_identifier": 0,
            "file_mode": 33188,
            "size": 0,
            "number_of_links": 1,
            "access_time": "2026-05-20T17:44:28Z",
            "modification_time": "2026-05-20T17:44:28Z",
            "change_time": "2026-05-20T17:44:28Z",
        }
        file_object = io.BytesIO(json.dumps(normalized_output).encode("utf-8"))

        with open(test_file, encoding="utf-8") as reference_file_object:
            result = validator.validate(reference_file_object, file_object)

        expected_result = {
            "additional_attributes": ["allocated", "group", "nfs_generation_number"],
            "missing_attributes": ["creation_time"],
            "value_mismatches": {
                "access_time": {
                    "issue": "value granularity mismatch",
                    "output_value": "2026-05-20T17:44:28Z",
                    "reference_value": "2026-05-20T17:44:28.893595285Z",
                },
                "change_time": {
                    "issue": "value granularity mismatch",
                    "output_value": "2026-05-20T17:44:28Z",
                    "reference_value": "2026-05-20T17:44:28.894595276Z",
                },
                "modification_time": {
                    "issue": "value granularity " "mismatch",
                    "output_value": "2026-05-20T17:44:28Z",
                    "reference_value": "2026-05-20T17:44:28.893595285Z",
                },
            },
        }
        self.assertEqual(result, expected_result)

    def test_validate_with_multiple_rules(self):
        """Tests the validate function uses the first rule that matches."""
        rules = [
            json_validator.ValidationRule(
                attributes=["size"], condition="size == 0", expected_value=1
            ),
            json_validator.ValidationRule(attributes=["size"], expected_value=2),
            json_validator.ValidationRule(attributes=["size"], expected_value=3),
        ]
        validator = json_validator.CliToolOutputJsonValidator(rules)

        result = validator.validate(
            io.StringIO('{"size": 4096}'), io.StringIO('{"size": 2}')
        )

        expected_result = {
            "additional_attributes": [],
            "missing_attributes": [],
            "value_mismatches": {},
        }
        self.assertEqual(result, expected_result)

    def test_validate_with_expected_granularity(self):
        """Tests the validate function with a granularity rule."""
        rule = json_validator.ValidationRule(
            attributes=["access_time"], expected_granularity="seconds"
        )
        validator = json_validator.CliToolOutputJsonValidator([rule])

        reference_file_object = io.StringIO(
            '{"access_time": "2026-05-20T17:44:28.893595285Z"}'
        )
        output_file_object = io.StringIO('{"access_time": "2026-05-20T17:44:28Z"}')

        result = validator.validate(reference_file_object, output_file_object)

        expected_result = {
            "additional_attributes": [],
            "missing_attributes": [],
            "value_mismatches": {},
        }
        self.assertEqual(result, expected_result)


class JsonValidatorScriptTest(test_lib.BaseTestCase):
    """Tests for running the JSON validator script."""

    def _run_script(self, reference_values, output_values, rules=None):
        """Runs the script with a reference file.

        Args:
          reference_values (dict[str, object]): values of the reference file.
          output_values (dict[str, object]): values provided on stdin.
          rules (Optional[str]): content of the validation rules file.

        Returns:
          tuple[int, str]: exit code and the data written to stdout.
        """
        with tempfile.TemporaryDirectory() as temporary_directory:
            reference_path = os.path.join(temporary_directory, "reference.json")
            with open(reference_path, "w", encoding="utf-8") as file_object:
                json.dump(reference_values, file_object)

            arguments = [reference_path]
            if rules is not None:
                rules_path = os.path.join(temporary_directory, "rules.yaml")
                with open(rules_path, "w", encoding="utf-8") as file_object:
                    file_object.write(rules)

                arguments = ["--rules", rules_path, reference_path]

            return test_lib.run_script(
                ["scripts", "json_validator.py"],
                arguments=arguments,
                input_data=json.dumps(output_values),
            )

    def test_exit_code(self):
        """Tests the exit code and output of the script."""
        exit_code, output = self._run_script({"size": 1}, {"size": 1, "name": "a"})
        self.assertEqual(exit_code, 0)
        expected_result = {
            "additional_attributes": ["name"],
            "missing_attributes": [],
            "value_mismatches": {},
        }
        self.assertEqual(json.loads(output), expected_result)

        exit_code, output = self._run_script({"name": "a", "size": 1}, {"size": 1})
        self.assertEqual(exit_code, 1)
        self.assertEqual(json.loads(output)["missing_attributes"], ["name"])

        exit_code, output = self._run_script({"size": 1}, {"size": 2})
        self.assertEqual(exit_code, 1)
        self.assertEqual(list(json.loads(output)["value_mismatches"]), ["size"])

    def test_rules_file(self):
        """Tests the script with a validation rules file."""
        rules = "rules:\n- attributes: [size]\n  expected_value: 2\n"
        exit_code, output = self._run_script({"size": 1}, {"size": 2}, rules=rules)
        self.assertEqual(exit_code, 0)
        self.assertEqual(json.loads(output)["value_mismatches"], {})

        # An empty rules file and a rules file without rules.
        for rules in ("", "rules:\n"):
            exit_code, _ = self._run_script({"size": 1}, {"size": 2}, rules=rules)
            self.assertEqual(exit_code, 1)

    def test_without_reference_file(self):
        """Tests the script without a reference file argument."""
        exit_code, output = test_lib.run_script(["scripts", "json_validator.py"])

        self.assertEqual(exit_code, 1)
        self.assertIn("Reference file missing.\n", output)
        self.assertIn("--rules", output)


if __name__ == "__main__":
    unittest.main()
