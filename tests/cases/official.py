# Copyright 2026 The alloy-trie-rattle Authors
# SPDX-License-Identifier: GPL-3.0-only
"""Turns the official trie tests into cases, and checks the roots in the answers.

  python3 -I official.py cases DIR > cases.txt
  python3 -I official.py check DIR ANSWERS

DIR holds the files of ethereum/tests in FILES. An entry whose value is null, or empty, removes the key. Besides each root,
the cases ask for a proof of every key that a test names, removed ones too, and `check` counts those that were answered.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cases import show
from keccak import keccak256

FILES = {
    "trietest": False,
    "trieanyorder": False,
    "trietest_secureTrie": True,
    "trieanyorder_secureTrie": True,
    "hex_encoded_securetrie_test": True,
}


def data(text):
    return bytes.fromhex(text[2:]) if text.startswith("0x") else text.encode()


def tests(folder):
    for name, secure in FILES.items():
        with open(os.path.join(folder, name + ".json")) as file:
            for title, test in json.load(file).items():
                pairs = test["in"].items() if isinstance(test["in"], dict) else test["in"]
                entries, keys = {}, []
                for key, value in pairs:
                    key = data(key)
                    key = (keccak256(key) if secure else key).hex()
                    keys.append(key)
                    entries.pop(key, None)
                    if value:
                        entries[key] = data(value)
                yield f"{name}: {title}", sorted(entries.items()), sorted(set(keys)), test["root"][2:]


def main():
    mode, folder = sys.argv[1:3]
    if mode == "cases":
        for _, entries, keys, _ in tests(folder):
            print("root", show(entries))
            for key in keys:
                print("prove", key or "-", show(entries))
        return
    with open(sys.argv[3]) as file:
        answers = iter(file.read().splitlines())
    roots = proofs = wrong = 0
    for title, _, keys, root in tests(folder):
        answer = next(answers)
        roots += 1
        if answer != root:
            wrong += 1
            print("wrong:", title, answer, root)
        for _ in keys:
            first = next(answers).split(".")[1]
            proofs += 1
            if keccak256(bytes.fromhex(first)).hex() != root:
                wrong += 1
                print("wrong first node:", title)
    assert next(answers, None) is None
    print(f"{roots} roots, {proofs} proofs, {wrong} wrong")
    sys.exit(wrong != 0)


if __name__ == "__main__":
    main()
