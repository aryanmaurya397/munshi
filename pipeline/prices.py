"""SIMULATED prices. No public price list exists, so a post's price is a fixed rule
on subscriber count, chosen before any plan was tested and labelled wherever shown."""
import math


def price(subs, level=1.0, slope=0.75):
    """About Rs 5,000 at 10k subscribers, 30,000 at 100k, 160,000 at 1M; in steps of 5,000."""
    return max(5_000, math.ceil(level * 5_000 * (max(subs, 10_000) / 10_000) ** slope / 5_000) * 5_000)
