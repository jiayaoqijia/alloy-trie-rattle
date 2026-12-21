# Copyright 2026 The alloy-trie-rattle Authors
# SPDX-License-Identifier: GPL-3.0-only
"""Keccak-256 as Ethereum has it, so that the cases need nothing but Python"""

MASK = (1 << 64) - 1
SHIFTS = [0, 1, 62, 28, 27, 36, 44, 6, 55, 20, 3, 10, 43, 25, 39, 41, 45, 15, 21, 8, 18, 2, 61, 56, 14]


def _constants():
    out, state = [], 1
    for _ in range(24):
        word = 0
        for j in range(7):
            if state & 1:
                word |= 1 << ((1 << j) - 1)
            state = (state << 1) ^ (0x171 if state & 0x80 else 0)
        out.append(word)
    return out


CONSTANTS = _constants()


def _turn(x, n):
    return ((x << n) | (x >> (64 - n))) & MASK if n else x


def _permute(a):
    for constant in CONSTANTS:
        c = [a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20] for x in range(5)]
        d = [c[(x + 4) % 5] ^ _turn(c[(x + 1) % 5], 1) for x in range(5)]
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _turn(a[x + 5 * y] ^ d[x], SHIFTS[x + 5 * y])
        a = [b[i] ^ (~b[(i + 1) % 5 + i // 5 * 5] & b[(i + 2) % 5 + i // 5 * 5]) & MASK for i in range(25)]
        a[0] ^= constant
    return a


def keccak256(data):
    data = bytearray(data)
    data.append(1)
    data.extend(bytes(-len(data) % 136))
    data[-1] |= 0x80
    a = [0] * 25
    for start in range(0, len(data), 136):
        for i in range(17):
            a[i] ^= int.from_bytes(data[start + 8 * i : start + 8 * i + 8], "little")
        a = _permute(a)
    return b"".join(word.to_bytes(8, "little") for word in a[:4])


assert keccak256(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
assert keccak256(b"\x80").hex() == "56e81f171bcc55a6ff8345e692c0f86e5b48e01b996cadc001622fb5e363b421"
