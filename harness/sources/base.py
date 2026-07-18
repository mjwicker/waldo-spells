"""Shared sampling utilities for corpus adapters."""

import random
from typing import Iterable, Iterator, TypeVar

T = TypeVar("T")


def reservoir_sample(iterable: Iterable[T], n: int, seed: int) -> list:
    """
    Return up to n items from iterable using reservoir sampling.
    Constant memory; safe for large files streamed lazily.
    """
    rng = random.Random(seed)
    reservoir = []
    for i, item in enumerate(iterable):
        if i < n:
            reservoir.append(item)
        else:
            j = rng.randint(0, i)
            if j < n:
                reservoir[j] = item
    return reservoir
