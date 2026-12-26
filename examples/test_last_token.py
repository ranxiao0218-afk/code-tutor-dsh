import unittest

import torch

from last_token import last_valid_logits


class LastTokenTests(unittest.TestCase):
    def test_all_nonempty_four_token_masks(self):
        # Use Python indexing as an independent reference for all 15 masks.
        masks = [[(row >> i) & 1 for i in range(4)] for row in range(1, 16)]
        logits = torch.arange(15 * 4 * 3).reshape(15, 4, 3)
        expected = torch.stack(
            [
                logits[b, max(i for i, bit in enumerate(row) if bit)]
                for b, row in enumerate(masks)
            ]
        )
        for dtype in (torch.long, torch.bool):
            actual = last_valid_logits(logits, torch.tensor(masks, dtype=dtype))
            torch.testing.assert_close(actual, expected)

    def test_invalid_masks(self):
        logits = torch.zeros(2, 2, 3)
        for mask in ([[1], [1]], [[1, 1], [0, 0]], [[1, 2], [1, 1]]):
            with self.subTest(mask=mask), self.assertRaises(ValueError):
                last_valid_logits(logits, torch.tensor(mask))
