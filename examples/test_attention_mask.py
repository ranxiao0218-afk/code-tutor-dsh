import unittest

import torch

from attention_mask import compare_masks


class AttentionMaskTests(unittest.TestCase):
    def test_nonempty_subsets_against_explicit_means(self):
        masks = torch.tensor([[bool(n & (1 << k)) for k in range(3)] for n in range(7)])
        values = torch.arange(7 * 3 * 2, dtype=torch.float64).reshape(7, 3, 2)
        expected = torch.stack(
            [row[~mask].mean(dim=0) for row, mask in zip(values, masks)]
        ).unsqueeze(1)
        for result in compare_masks(values, masks):
            torch.testing.assert_close(result, expected)

    def test_padding_values_cannot_change_output(self):
        mask = torch.tensor([[False, False, True]])
        for padding in (100.0, -100.0):
            values = torch.tensor([[[2.0], [6.0], [padding]]])
            for result in compare_masks(values, mask):
                self.assertAlmostEqual(result.item(), 4.0, places=5)

    def test_invalid_masks(self):
        values = torch.zeros(1, 3, 2)
        for mask in (
            torch.ones(1, 3, dtype=torch.bool),
            torch.zeros(1, 3),
            torch.zeros(1, 2, dtype=torch.bool),
        ):
            with self.assertRaises(ValueError):
                compare_masks(values, mask)
