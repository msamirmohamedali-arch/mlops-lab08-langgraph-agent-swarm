import unittest

from artifacts.approved_example import reverse_text


class ReverseTextTests(unittest.TestCase):
    def test_reverses_characters(self):
        self.assertEqual(reverse_text("abc"), "cba")

    def test_empty_string(self):
        self.assertEqual(reverse_text(""), "")

    def test_preserves_spaces_as_characters(self):
        self.assertEqual(reverse_text("a b"), "b a")


if __name__ == "__main__":
    unittest.main()
