# Third-party sources

What is new here is under the [GNU General Public License, version 3](LICENSE). This page lists what comes from
elsewhere, and whose terms still hold for it.

## evm-rattle

By the same author, under the GNU General Public License, version 3. The packages `trie` and `keccak` come from
[evm-rattle](https://github.com/jiayaoqijia/evm-rattle), and have its copyright line.

| Files | Commit | Changes |
|:--|:--|:--|
| `keccak` | `651a987` | Copyright lines |
| `trie/src/nodes.rt` | `651a987` | `prefix`, `under`, `node` and `put_child` are public, and the loop of `root` has become the function `longest` |
| `trie/src/lib.rt`, `trie/specs/Lemmas.antt`, `trie/proofs/Invariants.antt` | `651a987` | The names of these functions, and of the new lemmas |
| All other files in `trie`, but for the next two rows | `651a987` | Copyright lines, and the name of the package with RLP |
| `trie/specs/Lemmas/Order.antt` | `a644ae2e4c8b84f49055b6df8f4fe9a7ccbec2c5` | Copyright lines, and the same name |
| `trie/specs/Lemmas/Tree.antt` | New | |

evm-rattle names these as the sources of the two packages:

- `trie`: the [Yellow Paper](https://github.com/ethereum/yellowpaper), appendix D, under CC BY-SA 4.0,
  `merkle_patricia_trie.py` of [execution-specs](https://github.com/ethereum/execution-specs), under CC0 1.0, and for
  building the root from all entries at once [eth-rattle](https://github.com/jiayaoqijia/eth-rattle), by the same author,
  under GPL-3.0.
- `keccak`: NIST, [FIPS 202](https://csrc.nist.gov/pubs/fips/202/final), with Keccak's own padding, in the public domain.

## alloy-rlp-rattle

By the same author, under the GNU General Public License, version 3. The packages `alloy_rlp` and `word` are unchanged
copies from [alloy-rlp-rattle](https://github.com/jiayaoqijia/alloy-rlp-rattle) at commit
`193e020c09c78fb8b2d3b657ec659f1a15f0c120`. Its
[THIRD_PARTY.md](https://github.com/jiayaoqijia/alloy-rlp-rattle/blob/193e020c09c78fb8b2d3b657ec659f1a15f0c120/THIRD_PARTY.md)
says what they rest on: evm-rattle, the Yellow Paper, `ethereum-rlp`, and the names and texts of the Rust crate
`alloy-rlp`, by the Alloy contributors, under the MIT or Apache-2.0 license.

The logo's frame, the benchmark's frame and the layout of these pages come from there too.

## The Rust crate `alloy-trie`

By the Alloy contributors, under the [MIT](licenses/alloy-trie/LICENSE-MIT) or
[Apache-2.0](licenses/alloy-trie/LICENSE-APACHE) license, as you choose.

The names `HashBuilder`, `add_leaf`, `root`, `verify_proof` and `EMPTY_ROOT_HASH`, and what these take, follow version
0.9.9. The code is new. `tests/alloy` and `bench/rust` depend on the crate, and `cargo` downloads it. No copy of it is in
this repository.

## go-ethereum

`tests/geth` depends on [go-ethereum](https://github.com/ethereum/go-ethereum) 1.17.11, under LGPL-3.0, and `go`
downloads it. No copy of it is in this repository. `tests/geth/go.mod` and `go.sum` list what it needs.

## Ethereum's tests

`tests/run.sh` downloads five files of
[ethereum/tests](https://github.com/ethereum/tests/tree/c67e485ff8b5be9abc8ad15345ec21aa22e290d9/TrieTests), which are
under the [MIT license](licenses/ethereum-tests/LICENSE). Copyright 2014-2025 Ethereum Foundation. The example, the
README and `trie/src/tests.rt` have a few of their entries.

`tests/mainnet.json` has public data of Ethereum's mainnet, from the public nodes that the file names.

## Read for comparison

These were read to find out where implementations differ, and nothing was copied from them:
[ethrex](https://github.com/lambdaclass/ethrex), [py-trie](https://github.com/ethereum/py-trie),
[EthLib](https://github.com/ethereum/EthLib) and [EIP-1186](https://eips.ethereum.org/EIPS/eip-1186).

## Needed to build

[Rattle](https://github.com/anthropics/rattle) and its standard library are under the Apache License 2.0. They aren't
part of this repository, but a program that you build contains parts of them.
