# Copyright 2026 The alloy-trie-rattle Authors
# SPDX-License-Identifier: GPL-3.0-only
"""Writes the cases that the three programs answer. Each is one line:

  root ENTRIES                     the root of these entries, whose keys are in order
  prove KEY ENTRIES                the nodes that prove what KEY has
  verify ROOT KEY EXPECTED NODES   whether the proof is accepted

Keys are nibbles, one digit each. ENTRIES are KEY:VALUE with commas between them. EXPECTED is `none`, or `=` and the value.
NODES are the nodes from the root down, each after a dot. A list without items is `-`.

  python3 cases.py tries SEED COUNT > tries.txt
  python3 cases.py proofs SEED tries.txt ANSWERS... > proofs.txt

The second form takes the made proofs from the answers of other programs, and damages them. ANSWERS are tried in order.
"""

import random
import sys

from keccak import keccak256

DIGITS = "0123456789abcdef"


def show(entries):
    return ",".join(f"{key}:{value.hex()}" for key, value in entries) or "-"


def nodes_shown(nodes):
    return "".join("." + node.hex() for node in nodes) or "-"


# ---- Tries


def value(rng):
    size = rng.choice([1, 1, 1, 2, 3, 5, 20, 28, 29, 30, 31, 32, 33, 40, 55, 56, 70, 110, 300])
    return bytes(rng.randrange(256) for _ in range(size))


def path(rng, size, letters):
    return "".join(rng.choice(letters) for _ in range(size))


def trie(rng):
    """Keys of several shapes: hashes, short ones of one length, of several lengths, and with prefixes of each other"""
    kind = rng.randrange(6)
    count = rng.choice([0, 1, 1, 2, 2, 3, 4, 5, 8, 13, 20, 40]) if kind else rng.choice([1, 2, 3, 10, 30, 100])
    letters = DIGITS if rng.random() < 0.4 else rng.choice(["01", "0f", "123", "9abc"])
    found = {}
    for _ in range(count):
        if kind == 0:
            key = path(rng, 64, DIGITS)
        elif kind == 1:
            key = path(rng, 2, letters)
        elif kind == 2:
            key = path(rng, 6, letters)
        elif kind == 3:
            key = path(rng, 64, "0") if rng.random() < 0.1 else path(rng, 60, "0") + path(rng, 4, letters)
        elif kind == 4:
            key = path(rng, 2 * rng.randrange(5), letters)
        else:
            key = path(rng, rng.randrange(1, 9), letters)
        found[key] = value(rng)
    return sorted(found.items())


def asked(rng, entries):
    """A key that is there, one near it, or any other"""
    if entries and rng.random() < 0.85:
        key = rng.choice(entries)[0]
        way = rng.randrange(6)
        if way < 3 or not key:
            return key
        at = rng.randrange(len(key))
        if way == 3:
            return key[:at] + rng.choice(DIGITS) + key[at + 1 :]
        if way == 4:
            return key[: at - at % 2]
        return key + path(rng, 2, DIGITS)
    return path(rng, 2 * rng.randrange(1, 33), DIGITS)


def tries(seed, count):
    rng = random.Random(seed)
    for _ in range(count):
        entries = trie(rng)
        print("root", show(entries))
        for _ in range(3):
            key = asked(rng, entries)
            if len(key) <= 64:
                print("prove", key or "-", show(entries))


# ---- RLP


def header(base, size):
    if size < 56:
        return bytes([base + size])
    digits = size.to_bytes((size.bit_length() + 7) // 8, "big")
    return bytes([base + 55 + len(digits)]) + digits


def string(data):
    return data if len(data) == 1 and data[0] < 0x80 else header(0x80, len(data)) + data


def sequence(items):
    inside = b"".join(items)
    return header(0xC0, len(inside)) + inside


def compact(key, leaf):
    flag = 2 if leaf else 0
    digits = f"{flag + 1:x}{key}" if len(key) % 2 else f"{flag:x}0{key}"
    return bytes.fromhex(digits)


def split(data):
    """The items of a list, as they are encoded, or None"""
    try:
        first = data[0]
        if first < 0xC0:
            return None
        start, size = (1, first - 0xC0) if first < 0xF8 else long_size(data, first - 0xF7)
        inside = data[start : start + size]
        out = []
        while inside:
            first = inside[0]
            if first < 0x80:
                size = 1
            elif first < 0xB8:
                size = first - 0x80 + 1
            elif first < 0xC0:
                size = sum(long_size(inside, first - 0xB7))
            elif first < 0xF8:
                size = first - 0xC0 + 1
            else:
                size = sum(long_size(inside, first - 0xF7))
            if size > len(inside):
                return None
            out.append(inside[:size])
            inside = inside[size:]
        return out
    except IndexError:
        return None


def long_size(data, count):
    return 1 + count, int.from_bytes(data[1 : 1 + count], "big")


# ---- Damage


def hashed_again(nodes, at, node):
    """`node` at `at`, with the hashes above it changed to fit, so that only the node itself is wrong"""
    nodes = list(nodes)
    old = keccak256(nodes[at])
    nodes[at] = node
    for i in range(at - 1, -1, -1):
        new = keccak256(nodes[i + 1])
        before = nodes[i]
        nodes[i] = before.replace(old, new)
        old = keccak256(before)
    return nodes


def rebuilt(rng, node):
    """The node with one of its items changed"""
    items = split(node)
    if not items:
        return node + b"\0"
    way = rng.randrange(12)
    at = rng.randrange(len(items))
    if way == 0:
        items[at] = b"\x80"
    elif way == 1:
        items[at] = string(bytes(rng.randrange(256) for _ in range(rng.choice([1, 2, 31, 32, 33]))))
    elif way == 2:
        items.append(b"\x80")
    elif way == 3:
        items.pop()
    elif way == 4:
        items[at] = b"\xc0"
    elif way == 5:
        items[at] = b"\x81" + bytes([rng.randrange(128)])
    elif way == 6 and items[0]:
        # The first byte of a leaf's or an extension's key says what it is.
        text = bytearray(items[0])
        text[1 if len(text) > 1 else 0] ^= rng.choice([0x10, 0x20, 0x40, 0x80, 0x01, 0x0F])
        items[0] = bytes(text)
    elif way == 7:
        items[0] = string(compact(path(rng, rng.randrange(4), DIGITS), rng.random() < 0.5))
    elif way == 8:
        other = rng.randrange(len(items))
        items[at], items[other] = items[other], items[at]
    elif way == 9:
        items[at] = sequence([string(compact(path(rng, rng.randrange(6), DIGITS), True)), string(value(rng))])
    elif way == 10:
        # A length with a zero in front
        inside = b"".join(items)
        return b"\xf9" + len(inside).to_bytes(2, "big") + inside
    else:
        return sequence(items) + bytes([rng.randrange(256)])
    return sequence(items)


def changed(rng, nodes):
    """One byte of one node, without new hashes"""
    nodes = list(nodes)
    at = rng.randrange(len(nodes))
    node = bytearray(nodes[at])
    node[rng.randrange(len(node))] ^= 1 << rng.randrange(8)
    nodes[at] = bytes(node)
    return nodes


def damaged(rng, nodes):
    """Proofs that are wrong in one way, and the root that each one starts at"""
    root = keccak256(nodes[0])
    yield root, changed(rng, nodes)
    yield root, nodes[:-1]
    yield root, nodes[1:]
    yield root, nodes + [rng.choice(nodes)]
    yield root, nodes + [b"\x80"]
    yield root, []
    twice = rng.randrange(len(nodes))
    yield root, nodes[: twice + 1] + nodes[twice:]
    if len(nodes) > 1:
        yield root, [nodes[1], nodes[0]] + nodes[2:]
    yield keccak256(root), nodes
    for _ in range(4):
        at = rng.randrange(len(nodes))
        again = hashed_again(nodes, at, rebuilt(rng, nodes[at]))
        yield keccak256(again[0]), again
    at = rng.randrange(len(nodes))
    node = bytearray(nodes[at])
    node[rng.randrange(len(node))] ^= 1 << rng.randrange(8)
    again = hashed_again(nodes, at, bytes(node))
    yield keccak256(again[0]), again


# ---- Nodes that no trie has


def strange(rng, key, depth):
    """A node on the way of `key`, and the nodes below it that a proof lists. Much in it may be against the rules."""
    if depth == 0 or not key or rng.random() < 0.25:
        tail = key if rng.random() < 0.8 else path(rng, rng.randrange(4), DIGITS)
        return sequence([string(compact(tail, True)), string(value(rng) if rng.random() < 0.9 else b"")]), []
    if rng.random() < 0.5:
        size = rng.choice([0, 1, 1, 2, 3])
        part = key[:size] if rng.random() < 0.85 else path(rng, size, DIGITS)
        node, below = strange(rng, key[size:], depth - 1)
        link, more = linked(rng, node)
        return sequence([string(compact(part, False)), link]), more + below
    items = [b"\x80"] * rng.choice([16, 16, 16, 16, 16, 15, 17])
    node, below = strange(rng, key[1:], depth - 1)
    link, more = linked(rng, node)
    items[int(key[0], 16) % len(items)] = link
    if rng.random() < 0.5:
        items[rng.randrange(len(items))] = string(keccak256(node))
    items.append(string(value(rng)) if rng.random() < 0.3 else b"\x80")
    return sequence(items), more + below


def linked(rng, node):
    """A node inside another one, mostly as it should be"""
    way = rng.random()
    if way < 0.05:
        return node, []
    if way < 0.1:
        return string(keccak256(node)), [node]
    if way < 0.13:
        return b"\x80", []
    return (node, []) if len(node) < 32 else (string(keccak256(node)), [node])


# ---- The cases for a check


def case(root, key, expected, nodes):
    print("verify", root.hex(), key or "-", "none" if expected is None else "=" + expected.hex(), nodes_shown(nodes))


def read_entries(text):
    return {} if text == "-" else {k: bytes.fromhex(v) for k, v in (it.split(":") for it in text.split(","))}


def proofs(seed, tries_file, answers):
    rng = random.Random(seed)
    lines = open(tries_file).read().splitlines()
    given = [open(name).read().splitlines() for name in answers]
    for number, line in enumerate(lines):
        words = line.split(" ")
        if words[0] != "prove":
            continue
        answer = next((it[number] for it in given if it[number].startswith((".", "-"))), None)
        if answer is None or answer == "-":
            continue
        nodes = [bytes.fromhex(it) for it in answer.split(".")[1:]]
        key = "" if words[1] == "-" else words[1]
        there = read_entries(words[2]).get(key)
        root = keccak256(nodes[0])
        case(root, key, there, nodes)
        case(root, key, None if there is not None else value(rng), nodes)
        if there is not None:
            case(root, key, there[:-1] + bytes([there[-1] ^ 1]), nodes)
        other = asked(rng, list(read_entries(words[2]).items()))
        case(root, other, read_entries(words[2]).get(other), nodes)
        for start, wrong in damaged(rng, nodes):
            case(start, key, there if rng.random() < 0.8 else None, wrong)
        key = path(rng, 2 * rng.randrange(5), "0123") if rng.random() < 0.9 else path(rng, 64, DIGITS)
        node, below = strange(rng, key, rng.randrange(1, 7))
        for expected in dict.fromkeys((None, last_value(node, below))):
            case(keccak256(node), key, expected, [node] + below)
    empty = keccak256(b"\x80")
    for root in (empty, bytes(32), keccak256(b"")):
        for nodes in ([], [b"\x80"], [b""], [b"\x80", b"\x80"], [b"\x80", b"\xc0"], [b"\xc0"], [b"\xc1\x80"]):
            for expected in (None, b"\1", b""):
                case(root, "12", expected, nodes)


def last_value(node, below):
    """What a reader who follows the nodes to the end would find"""
    items = split((below or [node])[-1])
    while items and items[-1][0] >= 0xC0:
        items = split(items[-1])
    if not items or items[-1] == b"\x80":
        return None
    last = items[-1]
    return last if last[0] < 0x80 else last[1:] if last[0] < 0xB8 else last[1 + last[0] - 0xB7 :]


if __name__ == "__main__":
    if sys.argv[1] == "tries":
        tries(int(sys.argv[2]), int(sys.argv[3]))
    else:
        proofs(int(sys.argv[2]), sys.argv[3], sys.argv[4:])
