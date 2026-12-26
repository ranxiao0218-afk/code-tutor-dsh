"""Compare the last physical position with the last unmasked position."""

import torch


def last_valid_logits(logits: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    """Select [batch, vocab] from [batch, seq, vocab] using a binary keep mask."""
    if logits.ndim != 3 or mask.shape != logits.shape[:2]:
        raise ValueError("expected logits [B, T, V] and mask [B, T]")
    if not ((mask == 0) | (mask == 1)).all():
        raise ValueError("mask must contain only 0 and 1")
    if not mask.bool().any(dim=1).all():
        raise ValueError("each row needs at least one valid token")
    batch, steps = mask.shape
    positions = torch.arange(steps, device=logits.device)
    valid = mask.to(device=logits.device, dtype=torch.bool)
    last = torch.where(valid, positions, -1).amax(dim=1)
    return logits[torch.arange(batch, device=logits.device), last]


if __name__ == "__main__":
    # Each pair of scores identifies one position. No model download required.
    logits = torch.arange(16, dtype=torch.float32).reshape(2, 4, 2)
    mask = torch.tensor([[1, 1, 0, 0], [0, 0, 1, 1]])
    print("last column:", logits[:, -1, :].tolist())
    print("last valid: ", last_valid_logits(logits, mask).tolist())
