"""Shared pricing, shipping, and currency rules for AUREN commerce."""

CURRENCY = "INR"
STANDARD_SHIPPING_PAISE = 9900  # INR 99
FREE_SHIPPING_THRESHOLD_PAISE = 299900  # Free shipping above INR 2,999


def compute_shipping_paise(subtotal_paise: int) -> int:
    """Calculate shipping fee in paise (INR 99, free above INR 2,999)."""
    if subtotal_paise <= 0:
        return 0
    if subtotal_paise > FREE_SHIPPING_THRESHOLD_PAISE:
        return 0
    return STANDARD_SHIPPING_PAISE
