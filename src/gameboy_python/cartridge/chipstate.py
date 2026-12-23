# SPDX-License-Identifier: MIT
"""A chip's registers as bytes: eight for each named attribute, signed, low byte first."""

from __future__ import annotations

FIELD = 8


def pack(chip: object, names: tuple[str, ...]) -> bytes:
    return b"".join(
        int(getattr(chip, name)).to_bytes(FIELD, "little", signed=True) for name in names
    )


def unpack(chip: object, names: tuple[str, ...], data: bytes) -> bytes:
    """Set the attributes from ``data``, each as the type it has now; returns what is left."""
    for i, name in enumerate(names):
        value = int.from_bytes(data[i * FIELD : (i + 1) * FIELD], "little", signed=True)
        setattr(chip, name, type(getattr(chip, name))(value))
    return data[len(names) * FIELD :]
