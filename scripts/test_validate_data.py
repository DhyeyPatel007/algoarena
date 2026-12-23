"""Unit tests for validate_data.py. Run: python3 -m unittest scripts.test_validate_data
(or python3 scripts/test_validate_data.py from the repo root)."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import validate_data


def write(tmp, data):
    p = pathlib.Path(tmp) / "data.json"
    if isinstance(data, bytes):
        p.write_bytes(data)
    else:
        p.write_text(data if isinstance(data, str) else json.dumps(data))
    return p


CODING = {"topic": "Loops", "title": "Factorial", "stmt": "s", "code": "c",
          "logic": "l", "sampleIn": "", "sampleOut": "120"}


class ValidateDataTest(unittest.TestCase):
    def validate(self, data, kind="coding"):
        with tempfile.TemporaryDirectory() as tmp:
            return validate_data.validate(write(tmp, data), kind)

    def test_valid_entry_with_empty_sample_input(self):
        count, errors = self.validate([CODING])
        self.assertEqual((count, errors), (1, []))

    def test_missing_and_unexpected_fields(self):
        bad = dict(CODING, titel="typo")
        del bad["title"]
        _, errors = self.validate([bad])
        self.assertTrue(any("missing required field 'title'" in e for e in errors))
        self.assertTrue(any("unexpected field 'titel'" in e for e in errors))

    def test_duplicate_titles_and_bad_diff(self):
        _, errors = self.validate([CODING, dict(CODING, diff="Extreme")])
        self.assertTrue(any("duplicate title" in e for e in errors))
        self.assertTrue(any("diff 'Extreme'" in e for e in errors))

    def test_non_string_diff_is_reported_not_a_crash(self):
        # A list/dict diff is unhashable: checking it against the allowed
        # set directly raised TypeError and killed the whole validation.
        for bad_diff in (["Easy"], {"level": "Easy"}, 3, None):
            _, errors = self.validate([dict(CODING, diff=bad_diff)])
            self.assertTrue(any("diff" in e and "not in" in e for e in errors),
                            (bad_diff, errors))

    def test_near_duplicate_titles_and_padded_fields(self):
        _, errors = self.validate([CODING, dict(CODING, title=" factorial  ", topic="Loops ")])
        self.assertTrue(any("duplicate title" in e for e in errors))
        self.assertTrue(any("'title' has leading/trailing" in e for e in errors))
        self.assertTrue(any("'topic' has leading/trailing" in e for e in errors))

    def test_empty_required_and_non_string_fields(self):
        _, errors = self.validate([dict(CODING, topic="  ", code=42)])
        self.assertTrue(any("field 'topic' is empty" in e for e in errors))
        self.assertTrue(any("field 'code' must be a string" in e for e in errors))

    def test_top_level_shape_and_invalid_json(self):
        self.assertTrue(self.validate({"a": 1})[1])
        self.assertTrue(self.validate([])[1])
        self.assertTrue(self.validate("{not json")[1])
        self.assertTrue(self.validate([42])[1])

    def test_duplicate_json_keys_are_reported(self):
        raw = json.dumps([CODING]).replace(
            '"title": "Factorial"', '"title": "Hidden", "title": "Factorial"')
        _, errors = self.validate(raw)
        self.assertTrue(any("duplicate key 'title'" in e for e in errors), errors)

    def test_invalid_utf8_is_a_clean_error(self):
        count, errors = self.validate(b'[{"title": "\xff"}]')
        self.assertEqual(count, 0)
        self.assertTrue(any("not valid UTF-8" in e for e in errors), errors)

    def test_real_data_files_are_valid(self):
        for kind, name in (("coding", "java-coding.json"), ("output", "java-output.json")):
            count, errors = validate_data.validate(validate_data.BASE / "data" / name, kind)
            self.assertEqual(errors, [], name)
            self.assertGreater(count, 0, name)


if __name__ == "__main__":
    unittest.main()
