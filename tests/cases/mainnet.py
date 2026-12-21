# Copyright 2026 The alloy-trie-rattle Authors
# SPDX-License-Identifier: GPL-3.0-only
"""Proofs from Ethereum's mainnet.

  python3 -I mainnet.py fetch NUMBER > mainnet.json   asks public nodes for the proofs in block NUMBER
  python3 -I mainnet.py cases mainnet.json > cases.txt
  python3 -I mainnet.py check mainnet.json ANSWERS

The state root is taken from the block's header, whose hash is recomputed and compared with a second node's.
Each proof makes four cases: the right value, another value, no last node, and one changed byte. Only the first is accepted.
"""

import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cases import nodes_shown, sequence, split, string
from keccak import keccak256

PROOFS = "https://eth-mainnet.public.blastapi.io"
BLOCKS = "https://ethereum.public.blockpi.network/v1/rpc/public"
HASHES = "https://ethereum-rpc.publicnode.com"
SLOTS = ["0x0", "0x1", "0x2", "0x3", "0x" + "ab" * 32]
ACCOUNTS = {
    "0x00000000219ab540356cbb839cbe05303d7705fa": ["0x20", "0x41", "0x" + "ab" * 32],  # the deposit contract
    "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": SLOTS,  # USDC
    "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": SLOTS,  # WETH
    "0x0000000000000000000000000000000000000000": ["0x0"],  # an account without storage
    "0x000000000000000000000000000000000000dead": ["0x0"],
    "0x" + "ab" * 20: ["0x0"],  # made up, and expected to be absent
    "0x" + "5e" * 20: ["0x0"],
}


def ask(url, method, *params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    headers = {"Content-Type": "application/json", "User-Agent": "curl/8"}
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=60) as answer:
        answer = json.load(answer)
    if "result" not in answer:
        raise SystemExit(f"{method}: {answer}")
    return answer["result"]


def fetch(number):
    block = split(bytes.fromhex(ask(BLOCKS, "debug_getRawBlock", hex(number))[2:]))
    header = block[0]
    fields = split(header)
    assert int.from_bytes(fields[8][1:], "big") == number
    named = ask(HASHES, "eth_getBlockByNumber", hex(number), False)["hash"]
    assert keccak256(header).hex() == named[2:]
    accounts = []
    for address, slots in ACCOUNTS.items():
        accounts.append(ask(PROOFS, "eth_getProof", address, slots, hex(number)))
    out = {
        "source": {"proofs": PROOFS, "header": BLOCKS, "hash": HASHES},
        "number": number,
        "hash": named,
        "header": "0x" + header.hex(),
        "accounts": accounts,
    }
    json.dump(out, sys.stdout, indent=1)


def number_of(text):
    value = int(text, 16)
    return value.to_bytes((value.bit_length() + 7) // 8, "big")


def nodes_of(proof):
    return [bytes.fromhex(it[2:]) for it in proof]


def proofs(data):
    """(root, key, value or None, nodes)"""
    header = bytes.fromhex(data["header"][2:])
    assert keccak256(header).hex() == data["hash"][2:]
    state_root = split(header)[3][1:]
    for it in data["accounts"]:
        balance, nonce = number_of(it["balance"]), number_of(it["nonce"])
        storage_root, code = bytes.fromhex(it["storageHash"][2:]), bytes.fromhex(it["codeHash"][2:])
        absent = not balance and not nonce and code in (bytes(32), keccak256(b""))
        value = None if absent else sequence([string(nonce), string(balance), string(storage_root), string(code)])
        yield state_root, keccak256(bytes.fromhex(it["address"][2:])), value, nodes_of(it["accountProof"])
        for slot in it["storageProof"] if not absent else []:
            key = int(slot["key"], 16).to_bytes(32, "big")
            found = number_of(slot["value"])
            yield storage_root, keccak256(key), string(found) if found else None, nodes_of(slot["proof"])


def cases(data):
    """(the case, whether it is right)"""
    for root, key, value, nodes in proofs(data):

        def line(expected, some):
            expected = "none" if expected is None else "=" + expected.hex()
            return f"verify {root.hex()} {key.hex()} {expected} {nodes_shown(some)}"

        yield line(value, nodes), "yes"
        yield line(b"\x01" if value is None else None, nodes), "no"
        if nodes:
            last = bytearray(nodes[-1])
            last[len(last) // 2] ^= 1
            yield line(value, nodes[:-1]), "no"
            yield line(value, nodes[:-1] + [bytes(last)]), "no"


def main():
    if sys.argv[1] == "fetch":
        return fetch(int(sys.argv[2]))
    with open(sys.argv[2]) as file:
        data = json.load(file)
    if sys.argv[1] == "cases":
        for line, _ in cases(data):
            print(line)
        return
    with open(sys.argv[3]) as file:
        answers = file.read().splitlines()
    wanted = [it for _, it in cases(data)]
    wrong = sum(a != b for a, b in zip(answers, wanted)) + abs(len(answers) - len(wanted))
    absent = sum(value is None for _, _, value, _ in proofs(data))
    print(f"block {data['number']}: {wanted.count('yes')} proofs ({absent} of absence), {wanted.count('no')} damaged, {wrong} wrong")
    sys.exit(wrong != 0)


if __name__ == "__main__":
    main()
