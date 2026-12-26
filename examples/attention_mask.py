"""Make opposite boolean mask conventions observable using the same attention inputs."""

import torch
from torch import nn
from torch.nn import functional as F


@torch.inference_mode()
def compare_masks(values: torch.Tensor, padding: torch.Tensor):
    """Compare MHA and SDPA on [batch, tokens, width] with one identity-projected head."""
    if (
        values.ndim != 3
        or padding.shape != values.shape[:2]
        or padding.dtype != torch.bool
    ):
        raise ValueError("expected values [B, T, D] and boolean padding [B, T]")
    if padding.all(dim=-1).any():
        raise ValueError("each row needs a visible key")
    width = values.size(-1)
    layer = nn.MultiheadAttention(width, num_heads=1, bias=False, batch_first=True)
    layer = layer.to(values).eval()
    identity = torch.eye(width, dtype=values.dtype, device=values.device)
    layer.in_proj_weight.copy_(identity.repeat(3, 1))
    layer.out_proj.weight.copy_(identity)

    # Zero queries and keys make all visible values equally weighted.
    query = torch.zeros_like(values[:, :1])
    keys = torch.zeros_like(values)
    mha, _ = layer(query, keys, values, key_padding_mask=padding, need_weights=False)
    allowed = (~padding)[:, None, None, :]
    sdpa = F.scaled_dot_product_attention(
        query[:, None], keys[:, None], values[:, None], attn_mask=allowed
    )
    return mha, sdpa.squeeze(1)


if __name__ == "__main__":
    values = torch.tensor([[[2.0], [6.0], [100.0]]])
    padding = torch.tensor([[False, False, True]])
    mha, sdpa = compare_masks(values, padding)
    zeros = torch.zeros_like(values)
    wrong = F.scaled_dot_product_attention(
        zeros[:, :1], zeros, values, attn_mask=padding
    )
    print("MHA with padding mask:", mha.item())
    print("SDPA with keep mask:", sdpa.item())
    print("SDPA with unmodified padding mask:", wrong.item())
