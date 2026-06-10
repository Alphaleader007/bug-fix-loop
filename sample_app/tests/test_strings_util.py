"""Pre-existing regression tests for strings_util.

These already passed before the bug report came in. The harness must keep them
green: a "fix" that breaks one of these is not a fix.
"""
import unittest

from sample_app.strings_util import truncate


class TestTruncate(unittest.TestCase):
    def test_short_text_unchanged(self):
        self.assertEqual(truncate("hi", 10), "hi")

    def test_exact_length_unchanged(self):
        self.assertEqual(truncate("12345", 5), "12345")

    def test_truncated_text_signals_with_ellipsis(self):
        # When text is cut, the reader must be able to tell it was cut.
        result = truncate("hello world", 8)
        self.assertTrue(result.endswith("..."))

    def test_truncated_text_keeps_a_real_prefix(self):
        # The result should still start with the beginning of the input.
        result = truncate("hello world", 8)
        self.assertTrue(result.startswith("h"))

    def test_negative_max_len_rejected(self):
        with self.assertRaises(ValueError):
            truncate("anything", -1)


if __name__ == "__main__":
    unittest.main()
