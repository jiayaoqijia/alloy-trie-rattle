# Copyright 2026 The alloy-trie-rattle Authors
# SPDX-License-Identifier: GPL-3.0-only
"""Compares this library's answers with those of the two others, and gives the reason for each difference.

  python3 compare.py CASES RATTLE ALLOY GETH

`read` below is one more reading of a proof, written from the rules in the README and not from the library's code. Each other
program differs from these rules in the ways that `WAYS` lists. For a difference, the reason is the smallest set of these
ways with which `read` gives the other program's answer. The exit status is 1 if there is none, or if `read` without any of
them gives another answer than this library.
"""

import sys
from collections import Counter
from functools import lru_cache
from itertools import combinations
from multiprocessing import Pool

import keccak
from cases import compact, sequence, split, string

keccak256 = lru_cache(1000)(keccak.keccak256)
EMPTY = keccak256(b"\x80")
WAYS = {
    "geth": {
        "by hash": "it looks nodes up by their hash, so it doesn't matter if some are out of order or not used",
        "no empty": "it accepts no proof for an empty trie",
        "rest": "it ignores bytes after a node",
        "flags": "it doesn't check all of the four bits that come before a key",
        "empty extension": "an extension may have an empty key",
        "inner": "it also checks nodes inside others that aren't on the key's way",
    },
    "alloy": {
        "short root": "it refuses a root node of fewer than 32 bytes",
        "branch value": "it refuses a branch with a value, so no key may start with another key",
        "rest": "it ignores bytes after a node",
        "flags": "it doesn't check all of the four bits that come before a key",
        "empty extension": "an extension may have an empty key",
        "past": "it goes on below an extension with another key, as far as the proof does",
        "after empty": "it ignores all nodes after the node of an empty trie",
        "unchecked": "it checks only the links on the key's way, and a node of 32 bytes may be inside another one",
        "no link": "it refuses an extension without a child",
        "long key": "it refuses a node with a key of more than 64 nibbles",
        "shapes": "it refuses an extension inside a branch if its child isn't a branch",
    },
}


class No(Exception):
    """The proof is refused."""


def content(item):
    """The bytes of a string that is encoded in the shortest way"""
    if not item or item[0] >= 0xC0:
        raise No
    text = item if item[0] < 0x80 else item[1:] if item[0] < 0xB8 else item[1 + item[0] - 0xB7 :]
    if string(text) != item:
        raise No
    return text


def items_of(node, ways):
    items = split(node)
    if items is None or len(items) not in (2, 17):
        raise No
    whole = sequence(items)
    if whole != (node[: len(whole)] if "rest" in ways else node):
        raise No
    return items


def key_of(item, ways):
    """The nibbles in an item that is a key, and whether it is a leaf's"""
    text = content(item)
    if not text:
        if "flags" in ways and "geth" in ways:
            return "", False
        raise No
    digits, flag = text.hex(), text[0] >> 4
    path, leaf = digits[2 - flag % 2 :], flag > 1
    if "flags" in ways:
        if "alloy" in ways and flag > 3:
            raise No
    elif flag > 3 or compact(path, leaf) != text:
        raise No
    return path, leaf


def check_link(link, ways):
    if "unchecked" in ways:
        if len(link) > 33:
            raise No
    elif link[0] < 0xC0:
        if len(content(link)) not in (0, 32):
            raise No
    elif len(link) >= 32:
        raise No
    elif "inner" in ways:
        check_node(link, ways)


def check_node(node, ways):
    items = items_of(node, ways)
    if len(items) == 17:
        for it in items[:16]:
            check_link(it, ways)
        content(items[16])
    elif key_of(items[0], ways)[1]:
        content(items[1])
    else:
        check_link(items[1], ways)


def read(root, key, nodes, ways):
    """The value that the proof shows, or None if it shows that there is none"""
    if "no empty" in ways and root == EMPTY:
        raise No
    if not nodes:
        nodes = [b"\x80"]
    if "after empty" in ways and nodes[0] == b"\x80":
        nodes = nodes[:1]
    by_hash = {keccak256(it): it for it in nodes}
    used = 0

    def next_node(wanted, first=False):
        nonlocal used
        if "by hash" in ways:
            if wanted not in by_hash:
                raise No
            return by_hash[wanted]
        if used == len(nodes) or keccak256(nodes[used]) != wanted or (len(nodes[used]) < 32 and not first):
            raise No
        used += 1
        return nodes[used - 1]

    node = next_node(root, True)
    if "short root" in ways and len(node) < 32 and node != b"\x80":
        raise No
    walked, found, inside = "", None, None
    while node != b"\x80":
        items = items_of(node, ways)
        above = inside
        if len(items) == 17:
            for it in items[:16]:
                check_link(it, ways)
            value = content(items[16])
            if value and "branch value" in ways:
                raise No
            if len(walked) >= len(key):
                found = value or None if walked == key else None
                break
            digit = key[len(walked)]
            link, walked, inside = items[int(digit, 16)], walked + digit, "branch"
            if link == b"\x80":
                break
        else:
            part, leaf = key_of(items[0], ways)
            if len(part) > 64 and "long key" in ways:
                raise No
            walked += part
            if leaf:
                value = content(items[1])
                found = value if walked == key else None
                break
            link = items[1]
            check_link(link, ways)
            if not part and "empty extension" not in ways:
                raise No
            if link == b"\x80" and "no link" in ways:
                raise No
            if not key.startswith(walked):
                if "past" not in ways:
                    break
            if above == "branch" and "shapes" in ways and link[0] >= 0xC0 and len(split(link) or []) != 17:
                raise No
            if link == b"\x80":
                break
            inside = "extension"
        by_name = link[0] < 0xC0 or ("unchecked" in ways and len(link) == 33)
        if "past" in ways and by_name and not key.startswith(walked) and used == len(nodes):
            break
        if by_name:
            node, inside = next_node(link[1:] if len(link) == 33 and link[0] == 0xA0 else b""), None
        else:
            node = link
    if "by hash" not in ways and used != len(nodes):
        raise No
    return found


def answer(case, ways):
    root, key, expected, nodes = case
    try:
        return "yes" if read(root, key, nodes, ways) == expected else "no"
    except (No, IndexError):
        return "no"


def why(name, case, other):
    ways = WAYS[name]
    for size in range(1, 5):
        for some in combinations(ways, size):
            if answer(case, {name, *some}) == other:
                return "; ".join(ways[it] for it in some)
    return None


def why_made(name, words, mine, other):
    """The reason for a root or a made proof that differs"""
    if words[0] == "prove" and name == "geth" and other == "-" and mine == ".80":
        return "an empty trie has a proof without nodes there, and the node 0x80 here"
    if name == "alloy" and other == "panic" and words[-1].startswith(":"):
        return "it takes no empty key"
    if words[0] == "prove" and name == "alloy":
        nodes = other.split(".")[1:]
        if mine.split(".")[1:] == nodes[:1] + [it for it in nodes[1:] if len(it) >= 64]:
            return "its proofs also list nodes of fewer than 32 bytes, which are inside other ones"
    return None


def judge(answers):
    """What one case adds to the counts and to the reasons, and what has no reason"""
    text, mine, alloy, geth = answers
    counts, reasons, unknown = [], [], []
    words = text.split(" ")
    case = None
    if words[0] == "verify":
        nodes = [] if words[4] == "-" else [bytes.fromhex(it) for it in words[4].split(".")[1:]]
        expected = None if words[3] == "none" else bytes.fromhex(words[3][1:])
        case = (bytes.fromhex(words[1]), "" if words[2] == "-" else words[2], expected, nodes)
        counts.append(f"verify: {mine}")
        own = answer(case, set())
        counts.append(f"verify, the reading here: {'same' if own == mine else 'different'}")
        if own != mine:
            unknown.append((("the reading here", mine, own), text))
    for name, other in (("alloy", alloy), ("geth", geth)):
        if other == "skip":
            counts.append(f"{words[0]}, {name}: not asked")
            continue
        counts.append(f"{words[0]}, {name}: {'same' if mine == other else 'different'}")
        if mine == other:
            continue
        if case and other == "panic":
            reason = "it gives no answer for a path of more than 64 nibbles"
        elif case:
            reason = why(name, case, other)
            other = f"{other}, here {mine}"
        else:
            reason = why_made(name, words, mine, other)
            other = "other"
        if reason is None:
            unknown.append(((name, words[0], other), text))
        else:
            reasons.append(f"{words[0]}, {name} {other}: {reason}")
    return counts, reasons, unknown


def main():
    lines = [open(name).read().splitlines() for name in sys.argv[1:5]]
    assert len({len(it) for it in lines}) == 1
    counts, reasons, unknown = Counter(), Counter(), {}
    with Pool() as pool:
        for some, more, without in pool.imap_unordered(judge, zip(*lines), chunksize=200):
            counts.update(some)
            reasons.update(more)
            for group, text in without:
                unknown.setdefault(group, []).append(text)
    for part in (counts, reasons):
        for name, count in sorted(part.items()):
            print(f"{count:8} {name}")
        print()
    for group, cases in sorted(unknown.items()):
        print(len(cases), "without a reason:", *group, min(cases, key=len)[:1500])
    print(sum(map(len, unknown.values())), "without a reason")
    sys.exit(bool(unknown))


if __name__ == "__main__":
    main()
