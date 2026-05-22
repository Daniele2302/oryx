"""Tests for hashing utilities."""

from __future__ import annotations

import unittest

from src.utils.hashing import sha256_text


class HashingTests(unittest.TestCase):
    """Stable hash behavior."""

    def test_sha256_text_is_stable(self) -> None:
        self.assertEqual(sha256_text("example"), sha256_text(" example "))
        self.assertEqual(len(sha256_text("example")), 64)


if __name__ == "__main__":
    unittest.main()
