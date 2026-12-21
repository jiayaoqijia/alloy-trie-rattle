---
name: alloy-trie-rattle
description: "Use alloy-trie-rattle, Ethereum's Merkle Patricia trie (after the crate alloy-trie 0.9.9) with proofs, for Rattle. Use when Rattle code (.rt files) uses `alloy_trie::verify_proof`, `prove` or `HashBuilder`, has to check an `eth_getProof` answer or compute a state, storage, transaction or receipt root, when porting Rust code that uses the `alloy-trie` crate, or when a proof has to say what a trie's root commits to."
license: GPL-3.0-only
---

# alloy-trie-rattle

The core of Ethereum's Merkle Patricia trie, after the Rust crate `alloy-trie` 0.9.9. Its contracts are proved: an
accepted proof gives the value that the entries have, or there is a collision of Keccak-256, every key has a proof that is
accepted, and the builder gives the root that the definition gives.

## Set up

Rattle builds on x86-64 Linux only. On another system, work in a Linux machine that has a built checkout of
[Rattle](https://github.com/anthropics/rattle). This library is proved with Rattle's commit `3237c1496`.

1. Look for a checkout of `alloy-trie-rattle`. If there is none, clone
   `https://github.com/jiayaoqijia/alloy-trie-rattle.git` beside the project.
2. Add this to the project's `MODULE.bazel`, with the real paths. Every module has to use the same `rattle`.

   ```starlark
   bazel_dep(name = "rattle")
   local_path_override(module_name = "rattle", path = "../rattle/rattle")

   bazel_dep(name = "alloy_trie_rattle")
   local_path_override(module_name = "alloy_trie_rattle", path = "../alloy-trie-rattle")
   ```

3. Add `"@alloy_trie_rattle//alloy_trie"` to the `deps` of the target in `BUILD.bazel`, beside
   `"@rattle//library/std"`. Add `"@alloy_trie_rattle//keccak"` for `keccak::keccak256`, and `//proof` and `//trie` of the
   same module if your own contracts name their specs.

[`example`](../../example) is a whole program with contracts and their proof. Copy from it, since every build of the
library checks it.

## Call it

```rattle
use alloy_trie::{nibbles, prove, root, verify_proof, Entry, HashBuilder};
use keccak::keccak256;

// An answer to eth_getProof. `account` is the RLP of nonce, balance, storage root and code hash.
let key = nibbles(&keccak256(&address));
let is_there = verify_proof(&state_root, &key, Some(&account), &account_proof).is_ok();
let is_absent = verify_proof(&state_root, &key, None, &account_proof).is_ok();

// A root, from keys in rising order
let mut builder = HashBuilder::new();
builder.add_leaf(&key, &account)?;
let root = builder.root();

// A proof, from all entries in any order
let nodes: Vec<Vec<u8>> = prove(&entries, &key);
```

- **Keys are nibbles**, numbers below 16 in a `&[u8]`, and not bytes. `nibbles` makes them. There is no type `Nibbles`.
- **State and storage hash their keys.** Use `keccak256` of the address, or of the 32 bytes of the slot.
- **A storage value is the RLP of the number**, without zeros in front. A slot that is 0 is absent, so pass `None`.
- `proven_value(root, key, proof)` gives the value instead of comparing it.
- `add_leaf` gives an error for a key that doesn't come after the last one. In the crate, that is a panic.
- Leave out entries with an empty value. Neither `root` nor `add_leaf` does it for you.
- `ordered_root` is for transactions, receipts and withdrawals: their keys are the RLP of 0, 1, 2 and so on.
- An error means that the proof is bad, not that the key is absent. Absence is `Ok` with `expected` as `None`.
- `add_branch`, `ProofRetainer`, `TrieAccount` and the masks of the crate are missing.
- **Take the root from a source that you trust.** Whoever chooses the root can prove anything.

## Prove with it

| Word | From | Meaning |
|:--|:--|:--|
| `root entries` | `Rattle.trie.specs` | The root by the definition |
| `Entries entries` | `Rattle.proof.specs` | Keys are nibbles and differ, and no value is empty |
| `find key entries` | `Rattle.proof.specs` | `some value`, or `none` |
| `Proves nodes root key answer` | `Rattle.proof.specs` | These nodes prove this answer |
| `Collision nodes others` | `Rattle.proof.specs` | A node of each list, which differ and have the same hash |
| `seen expected` | `Rattle.proof.specs` | What an `Option<&[u8]>` holds, as a value |
| `Builds builder entries` | `Rattle.builder.specs.Builds` | The builder has taken these entries, in this order |

| After | The fact is |
|:--|:--|
| `verify_proof(root, key, expected, nodes)` gives `Ok(())` | Clause `sound`: for all `entries` with `Entries entries` and this root, `seen expected ≡ find key.now entries`, or a `Collision` |
| It gives an error | Clause `refused`: the nodes don't prove that |
| `prove(entries, key)` | Clause `proves`: the result proves `find key.now entries.now` |
| `builder.root()` | `result ≡ root entries`, if `Builds builder entries` |

A contract that joins two of these, which the default tactic proves without help:

```rattle
ghost { from Rattle.proof.specs use Entries, find, seen };

#[total]
pub fn made_and_checked(entries: &[Entry], key: &[u8], expected: Option<&[u8]>) -> Result<(), ProofError>
    ensures { Entries entries.now → seen expected ≡ find key.now entries.now → result ≡ Ok tt }
{
    verify_proof(&root(entries), key, expected, &prove(entries, key))
}
```

- **Never drop the case of a collision**, and never add an axiom that there is none. Such an axiom is false, and then
  every theorem holds. Pass the case on in your own contract.
- The theorem is about the root of some entries. To say that a value is the one in Ethereum's state, let your contract
  take the entries of the state as a hypothesis: `root.now ≡ root_of entries`.
- An error's name isn't in the contracts, so no proof can use it.

## Check your work

- `bazel run //PACKAGE:NAME.dev` lists open goals in seconds to minutes, but gives no verdict. Only `bazel build` with
  exit status 0 does.
- The first build also checks Rattle's standard library, which takes about half an hour on 8 cores.
- If a goal stays open, strengthen an invariant or add a lemma. Don't weaken a contract, and don't use `unproved`,
  `proved = False` or an axiom, because then the proof says nothing.
- Rattle's own `rattle` and `antt` skills explain contracts, invariants and tactics.

## License

The library is under GPL-3.0. Tell the user if their project isn't under a compatible license, because a program that
contains the library can then not be distributed.
