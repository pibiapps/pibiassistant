"""Format String templates must not reach files or memory."""

import unittest

from pibiassistant.utils.safe_format import safe_format


class TestSafeFormat(unittest.TestCase):
    def test_plain_fields_and_specs(self):
        self.assertEqual(safe_format("Hola {name}, {n:>4} {x:.2f} {name!r}", {"name": "Ana", "n": 7, "x": 1.234}), "Hola Ana,    7 1.23 'Ana'")

    def test_attribute_and_index_traversal_rejected(self):
        for t in ("{a.__class__}", "{a[0]}", "{a.b}"):
            with self.assertRaises(ValueError):
                safe_format(t, {"a": "x"})

    def test_nested_width_rejected(self):
        with self.assertRaises(ValueError):
            safe_format("{n:>{n}}", {"n": 10**9})
        with self.assertRaises(ValueError):
            safe_format("{n:>9999}", {"n": 1})

    def test_missing_argument_is_keyerror(self):
        with self.assertRaises(KeyError):
            safe_format("{x}", {})

    def test_output_cap(self):
        with self.assertRaises(ValueError):
            safe_format("{a}{a}", {"a": "x" * 150_000})

