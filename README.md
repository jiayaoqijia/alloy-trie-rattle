<p align="center">
  <img src="docs/logo.svg" width="112" alt="" />
</p>

<h1 align="center">alloy-trie-rattle</h1>

<p align="center">
  <strong>Ethereum's Merkle Patricia trie, where an accepted proof means what it says</strong>
  <br />
  After the Rust crate <a href="https://github.com/alloy-rs/trie"><code>alloy-trie</code></a>, in <a href="https://github.com/anthropics/rattle">Rattle</a>
</p>

<p align="center">
  <a href="#formal-verification"><img src="https://img.shields.io/badge/proofs-machine--checked-brightgreen" alt="proofs: machine-checked" /></a>
  <img src="https://img.shields.io/badge/unsafe-none-brightgreen" alt="unsafe: none" />
  <img src="https://img.shields.io/badge/axioms-none-brightgreen" alt="axioms: none" />
  <a href="#tests"><img src="https://img.shields.io/badge/tested%20against-alloy--trie%20and%20go--ethereum-blue" alt="tested against alloy-trie and go-ethereum" /></a>
</p>

<p align="center">
  <a href="https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56"><img src="https://img.shields.io/badge/Rattle-3237c1496-blue?logo=anthropic&amp;logoColor=white" alt="Rattle: 3237c1496" /></a>
  <img src="https://img.shields.io/badge/platform-x86--64%20Linux-555555?logo=linux&amp;logoColor=white" alt="platform: x86-64 Linux" />
  <a href="#use-it-with-an-ai-model"><img src="https://img.shields.io/badge/AI%20skill-included-d97757?logo=claude&amp;logoColor=white" alt="AI skill: included" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-a42e2b?logo=gnu&amp;logoColor=white" alt="license: GPL-3.0" /></a>
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> &middot;
  <a href="#formal-verification">Formal verification</a> &middot;
  <a href="#design">Design</a> &middot;
  <a href="#api">API</a> &middot;
  <a href="#what-differs">What differs</a> &middot;
  <a href="#tests">Tests</a> &middot;
  <a href="#benchmarks">Benchmarks</a> &middot;
  <a href="#use-it-with-an-ai-model">AI skill</a> &middot;
  <a href="#faq">FAQ</a>
</p>

---

> [!WARNING]
> **This is a research project, and it isn't ready for production.** Rattle is itself a research preview, and
> nobody has audited this code for security. The interface may change without notice.

> [!IMPORTANT]
> - **This is the core of the crate, not all of it.** There are roots, proofs of single values and their check. Branch
>   nodes given from outside, stored updates, proofs for many keys at once and the account type are
>   [missing](#what-is-missing).
> - **It accepts and refuses other proofs than the crate does** in some cases that no honest prover makes, and it takes
>   keys that the crate doesn't. [The list](#what-differs).
> - **A proof is only as good as its root.** Take the root from a block header that you trust.

Ethereum keeps its accounts and their storage in Merkle Patricia tries. The hash of the root node, 32 bytes, stands for
all entries, so whoever has it can check a single value with a few nodes that somebody else sends. That check reads
bytes from strangers, and a mistake in it can be worth money. This library has the check, a way to make such proofs, and
a builder for the root.

```rust
use alloy_trie::{nibbles, prove, verify_proof, Entry, HashBuilder};

let mut entries = Vec::new();
let mut builder = HashBuilder::new();
for (key, value) in [("do", "verb"), ("dog", "puppy"), ("horse", "stallion")] {
    let path = nibbles(key.as_bytes());
    builder.add_leaf(&path, value.as_bytes())?;
    entries.push(Entry { path, value: value.as_bytes().to_vec() });
}
let root = builder.root();

let dog = nibbles(b"dog");
let proof = prove(&entries, &dog);
assert!(verify_proof(&root, &dog, Some(b"puppy"), &proof).is_ok());
assert!(verify_proof(&root, &dog, Some(b"kitten"), &proof).is_err());
```

| Claim | Basis |
|:--|:--|
| If `verify_proof` accepts a value, or that there is none, for the root of some entries, then the entries say the same, or two different byte strings with the same Keccak-256 hash are at hand | **Proved**, for every input |
| `verify_proof` refuses only what isn't a proof by the [definition](proof/specs/Lib.antt), and accepts each proof that `prove` makes | **Proved**, for every input |
| `HashBuilder` and `root` give the root that the definition gives | **Proved**, for every input |
| Nothing reads or writes memory that it shouldn't, no call panics, and every call ends | **Proved**, for every input |
| The definition is Ethereum's: roots and proofs are those of alloy-trie 0.9.9 and go-ethereum 1.17.11, and of Ethereum's own tests | **Tested**, on 9,382 roots and 26,796 made proofs |
| On 463,494 more proofs, most of them damaged, each different answer of the other two has a known reason | **Tested** |
| Checking a proof takes about 0.9 times as long as with the crate, and a root about 1.3 times | **Measured**, on one machine |

**Related work.** [EthLib](https://github.com/ethereum/EthLib), by the Ethereum Foundation, has a verified trie in Lean 4.
Its theorems also say that a checked proof binds the value unless Keccak-256 has a collision, and that made proofs are
accepted. [evm-rattle](https://github.com/jiayaoqijia/evm-rattle), by the same author, has the roots that this library
started from.

## Features

- **Proofs of presence and of absence.** Nodes inside other nodes, values in branches and empty tries are all covered.
- **Strict.** A proof has to be complete, in order and without spare nodes, and each node has to be encoded in the one
  right way.
- **No recursion while checking.** A hostile proof can't use up the stack.
- **A builder with little memory.** `HashBuilder` keeps only the branches on the last key's way.
- **No `unsafe`.**

## Quickstart

You need x86-64 Linux with AVX2, gcc, Python 3 and [Bazelisk](https://bazel.build/install/bazelisk), installed as
`bazel`. Rattle has no package manager and no binary release, so build its compiler from source first. That takes four
to six hours, needs [rustup](https://rustup.rs) and 32 GiB of memory, and has to be done once. Rattle's
[README](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source)
says more.

```bash
# Rattle, at the commit that this repository is proved with
git clone https://github.com/anthropics/rattle.git
git -C rattle checkout 3237c1496
(cd rattle/antt && rustup target add x86_64-unknown-linux-musl)
(cd rattle/rattle && ./bootstrap.sh)

# This repository, beside it
git clone https://github.com/jiayaoqijia/alloy-trie-rattle.git
cd alloy-trie-rattle
```

Then check every proof, and run the tests:

```bash
bazel build //...
bazel test //...
bazel run //example

# Compare with alloy-trie and go-ethereum. This needs Rust and Go too.
tests/run.sh
```

The first build also checks the proofs of Rattle's standard library, which takes most of the time. From an empty
cache, all of it took six minutes on 32 processors.

### In your own project

Add the modules to your `MODULE.bazel`, with the paths of your checkouts:

```starlark
bazel_dep(name = "rattle")
local_path_override(module_name = "rattle", path = "../rattle/rattle")

bazel_dep(name = "alloy_trie_rattle")
local_path_override(module_name = "alloy_trie_rattle", path = "../alloy-trie-rattle")
```

and depend on the library in your `BUILD.bazel`:

```starlark
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "app",
    deps = [
        "@alloy_trie_rattle//alloy_trie",
        "@rattle//library/std",
    ],
)
```

## Formal verification

`bazel build` checks the proof of every contract, and makes no executable if one fails. The contracts rest on three
definitions, on numbers and lists of bytes:

- [`trie/specs/Lib.antt`](trie/specs/Lib.antt) says what the root of some entries is. It follows appendix D of the
  Yellow Paper and Ethereum's executable specification.
- [`proof/specs/Lib.antt`](proof/specs/Lib.antt) says what a node is, how a key goes through it, and when nodes prove a
  value.
- [`keccak/specs/Lib.antt`](keccak/specs/Lib.antt) and [`alloy_rlp/specs`](alloy_rlp/specs) say what Keccak-256 and RLP
  are.

The main theorem is about these definitions, and not about code. It is `sound` in
[`proof/specs/Laws.antt`](proof/specs/Laws.antt):

```
sound : (entries : List Entry) (nodes : List (List ℕ)) (key : List ℕ) (answer : Option (List ℕ))
  → Entries entries → Small nodes → Proves nodes (root entries) key answer
  → (answer ≡ find key entries) ⊎ Collision (read nodes) (path_nodes entries key)
```

`Entries` says that keys are made of nibbles and differ, and that no value is empty. `Small` says that no node has 2^64
bytes, which holds for all that fits in memory. `find` looks the key up in the list. `Collision` is two byte strings that
differ and have the same Keccak-256 hash: one is a node of the proof, and the other a node of the proof that the
entries themselves give for this key. So anyone who has the entries and a wrong proof that was accepted can write the
collision down.

> [!NOTE]
> The theorem can't leave out the second case. Hashes are shorter than nodes, so collisions exist, though nobody has
> found one. An axiom that there are none would be false, and everything follows from a false axiom.

```mermaid
flowchart LR
    src["<b>src</b><br/>code with contracts"] --> rattle["<b>rattle</b><br/>the compiler"]
    specs["<b>specs</b><br/>tries as definitions"] --> rattle
    rattle --> goals["proof goals"]
    goals --> antt{"<b>AnTT</b><br/>the proof checker"}
    proofs["<b>proofs</b> and <b>lemmas</b><br/>answers to the goals"] --> antt
    antt -- "each goal is proved" --> exe["x86-64 executable"]
    antt -- "a goal is open" --> stop["no executable"]
    classDef good fill:#d3f9d8,stroke:#2b8a3e,color:#1b1b1b
    classDef bad fill:#ffe3e3,stroke:#c92a2a,color:#1b1b1b
    class exe good
    class stop bad
```

### What is proved

| Function | Promise |
|:--|:--|
| `verify_proof` gives `Ok` | The nodes prove this value, or its absence, for this root and key. If the root is that of some entries, they have that value for the key, or there is a `Collision` |
| `verify_proof` gives an error | The nodes don't prove that |
| `proven_value` | The one answer that the nodes prove, or an error if they prove none |
| `prove` | Nodes that prove what the entries have for the key, whether it is there or not |
| `root`, `ordered_root` | The root that the definition gives |
| `HashBuilder::add_leaf` gives `Ok` | The key is made of nibbles and comes after all earlier ones, and the builder now holds one more entry |
| `HashBuilder::add_leaf` gives an error | One of these isn't so, and the builder is as before |
| `HashBuilder::root` | The same as `root` of all entries so far |

That `verify_proof` accepts what `prove` makes follows from the two contracts. The [example](example/src/main.rt) has it
as a contract of its own:

```rust
pub fn made_and_checked(entries: &[Entry], key: &[u8], expected: Option<&[u8]>) -> Result<(), ProofError>
    ensures { Entries entries.now → seen expected ≡ find key.now entries.now → result ≡ Ok tt }
{
    verify_proof(&root(entries), key, expected, &prove(entries, key))
}
```

It is also proved that the order of the entries doesn't matter to `root`: `root_order` in
[`Order.antt`](trie/specs/Lemmas/Order.antt).

### What the proofs rest on

> [!NOTE]
> Formal verification is never absolute. It moves the trust from the code to a smaller set of things.

- **The definitions and the contracts.** A proof shows that the code does what they say, not that they say what you
  want. That the definitions are Ethereum's is tested, not proved. Read them.
- **Keccak-256.** No theorem says that a collision is hard to find. That is what the world believes.
- **Rattle.** The proof is as good as AnTT's checker, the front end that reads the source, the contracts of the standard
  library, and the model of the processor and of Linux. Rattle's [threat
  model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
  lists these, with the holes that are known.
- **The whole program.** Rattle gives its guarantee to an executable, and the contracts of a library hold in one that
  it has verified. [`tests/answers`](tests/answers) is such a program.

**The proofs say nothing about which error comes back**, only that one does. They say nothing about time either, and a
program can still end because it has no stack or heap left.

[SOUNDNESS.md](SOUNDNESS.md) has the whole list.

## What it took

Lines, without tests, comments and blank ones:

| | Code | Contracts and specification | Proofs |
|:--|--:|--:|--:|
| New here: `proof`, `builder`, `alloy_trie` | 393 | 276 | 3,866 |
| From sister projects: `trie`, `keccak`, `alloy_rlp`, `word` | 1,116 | 425 | 3,392 |

## Design

A proof is a list of nodes from the root down. The check goes through them in one loop:

```mermaid
flowchart LR
    first["first node<br/>has the root's hash?"] --> step["<b>step</b><br/>read the node,<br/>follow the key"]
    step -- "a node inside" --> step
    step -- "a hash" --> next["next node<br/>has that hash?"]
    next --> step
    step -- "the key ends" --> spare["any nodes left?"]
    spare -- "none" --> answer["the value,<br/>or that there is none"]
    first -- "no" --> error["Error"]
    next -- "no" --> error
    step -- "not a node" --> error
    spare -- "some" --> error
    classDef step fill:#d0ebff,stroke:#1971c2,color:#1b1b1b
    classDef done fill:#d3f9d8,stroke:#2b8a3e,color:#1b1b1b
    classDef bad fill:#ffe3e3,stroke:#c92a2a,color:#1b1b1b
    class first,step,next,spare step
    class answer done
    class error bad
```

A node of fewer than 32 bytes is inside the one above it. A proof doesn't list it, and it is read from there. Each round
reads a part of the last node or takes a new one, so the work grows with the size of the proof.

`HashBuilder` keeps a stack of open branches, those that the last key goes through. A new key shows which of them can get
no more children. These are closed, from the deepest one up, and each becomes one link in the branch above.

`prove` starts from all entries and computes the nodes on the key's way. It is simple rather than fast, and makes one
proof at a time.

## API

| Part | Available |
|:--|:--|
| Checking | `verify_proof(root, key, expected, proof)`, `proven_value(root, key, proof)`, `ProofError` |
| Making | `prove(entries, key)` |
| Roots | `HashBuilder` with `new`, `add_leaf` and `root`, `AddError`, `root(entries)`, `ordered_root(values)`, `EMPTY_ROOT_HASH` |
| Keys | `nibbles(bytes)`, `Entry` |

Keys are in nibbles, half-bytes from 0 to 15, one in each `u8`. For the state of an account, the key is
`nibbles(&keccak256(address))`, and the value is the account's RLP.

### What is missing

- `HashBuilder::add_branch`, updated branch nodes (`BranchNodeCompact`, `TrieMask`), `split` and other ways to go on from
  a stored state.
- `ProofRetainer`, `ProofNodes` and decoded nodes. `prove` makes a proof for one key from all entries.
- `TrieAccount`, and the module `root` with roots for accounts and storage in one call.
- The type `Nibbles`, which holds up to 64 nibbles in 32 bytes. Keys are slices here.
- A `no_std` build.

### What differs

Specifications leave some things open, and clients differ. These are the choices here. The comparison with alloy-trie
0.9.9 and go-ethereum 1.17.11 found no other kind of difference.

| Question | Here | alloy-trie | go-ethereum |
|:--|:--|:--|:--|
| May a key begin with another key, so that a branch has a value? | Yes | No, a proof with such a branch is refused | Yes |
| How long may a key be? | Any length | Up to 64 nibbles | Any even count of nibbles |
| What happens to a key out of order in the builder? | An error, and nothing changes | It panics | It sorts them itself, or gives an error in its `StackTrie` |
| Are nodes in order, without spare ones? | Required | Required, but for nodes after an empty trie's | They are looked up by hash, so neither matters |
| Which nodes does a made proof list? | The root, and those of 32 bytes or more | Also the shorter ones, which are in the node above anyway | The same as here |
| What proves absence in an empty trie? | No nodes, or the node `0x80`. `prove` gives the latter | The same | It makes a proof without nodes, and accepts none |
| May the root node be shorter than 32 bytes? | Yes | Refused | Yes |
| Bytes after a node? | Refused | Ignored | Ignored |
| Wrong flag bits before a key? | Refused | Partly ignored | Ignored |
| An extension with an empty key? | Refused | Accepted | Accepted |
| A node of 32 bytes or more inside another one? | Refused | 32 or 33 bytes are accepted | Refused |
| A wrong link that isn't on the key's way? | Refused | Accepted up to 33 bytes | Refused |
| A wrong node inside another one that isn't on the key's way? | Accepted | Accepted | Refused |
| An extension whose key isn't the one asked for? | The search ends, and the proof has to end there too | It may go on below, as far as it likes | The search ends |
| An extension whose child is no branch? | Followed | Refused in some places | Followed |

Nothing in the lower half of the table is ever in an honest proof, since no trie has such nodes. The theorem holds
for all of them: whatever a strange proof shows for a real root is true, or gives a collision.

`Entries` asks for values that aren't empty. In Ethereum, an empty value means that the key isn't there, so leave such
entries out. The functions don't check this, and give the root that the definition gives.

## Use it with an AI model

[`skills/alloy-trie-rattle`](skills/alloy-trie-rattle/SKILL.md) is a skill for Claude Code and other tools that read
[Agent Skills](https://agentskills.io). It tells the model how to add the library to a project, what each function
promises, and how to use that in a proof. In Claude Code:

```
/plugin marketplace add jiayaoqijia/alloy-trie-rattle
/plugin install alloy-trie-rattle@alloy-trie-rattle
```

Or copy the folder into your tool's folder of skills:

```bash
cp -r skills/alloy-trie-rattle ~/.claude/skills/
```

Then ask for what you need, for example:

> Check an `eth_getProof` answer for an account against the state root of a header, and prove that an accepted balance
> is the one in the state.

Rattle's own [two skills](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/skills)
help with the language and its proofs, so install them too.

## Layout

| Folder | Contents |
|:--|:--|
| [`alloy_trie`](alloy_trie) | The package to depend on. It has the names of all the others in one place |
| [`proof`](proof) | Checking and making proofs of single values, with the theorems in [`specs/Laws.antt`](proof/specs/Laws.antt) |
| [`builder`](builder) | `HashBuilder` |
| [`trie`](trie) | Roots from all entries at once, and the definition of a trie |
| [`keccak`](keccak), [`alloy_rlp`](alloy_rlp), [`word`](word) | Keccak-256, RLP and 256-bit numbers |
| [`example`](example) | A small program with contracts and their proof, to start from |
| [`skills`](skills) | The [skill for AI models](#use-it-with-an-ai-model) |
| [`tests`](tests) | The comparison with alloy-trie and go-ethereum, and proofs from the mainnet |
| [`bench`](bench) | The benchmarks, here and in Rust |

In each package, `src` has the code with its contracts, `specs` the definitions, `proofs` the answers to the goals and
`lemmas` or `specs/Lemmas` what they need.

## Tests

[`tests/run.sh`](tests/run.sh) gives the same cases to a proved program with this library, to the crate alloy-trie 0.9.9
and to go-ethereum 1.17.11, and compares the answers. These are the numbers for seed 20261221 and 10,000 random tries:

| What | Cases | alloy-trie | go-ethereum |
|:--|--:|:--|:--|
| Roots of random tries | 10,000 | 8,405 the same, 52 refused, 1,543 not asked | 8,729 the same, 1,271 not asked |
| Made proofs, byte for byte | 28,591 | 20,254 the same, 3,552 with short nodes too, 156 refused, 4,629 not asked | 22,753 the same, 2,025 without a node for an empty trie, 3,813 not asked |
| Checked proofs, 83,120 of them right | 463,494 | 429,753 the same, 32,529 different, 1,212 not asked | 349,025 the same, 99,515 different, 14,954 not asked |
| Official tests: roots | 25 | All 25 are the published ones | |
| Official tests: made proofs | 134 | 103 the same, 3 with short nodes too, 28 not asked | 84 the same, 50 without a node for an empty trie |
| Mainnet: proofs of 7 accounts and 15 storage slots | 22 | All accepted, 10 of them of absence | 20 accepted, 2 refused, for empty tries |
| The same with a wrong value or a damaged node | 62 | All refused by all three | |

alloy-trie isn't asked about keys that begin with other keys or have more than 64 nibbles, and go-ethereum not about odd
counts of nibbles. For 643 of the roots and 1,929 of the made proofs, that leaves neither of them. The proofs still
cover these cases, but no other program has confirmed the definition there. 82,622 of the 99,515 different answers of
go-ethereum come from proofs with nodes that are spare or out of order.

For the checked proofs, [`compare.py`](tests/cases/compare.py) has a fourth reading of each proof, written from the
rules above. It agrees with this library on every case. It also knows the ways in which the other two differ from these
rules, which are those in the [table](#what-differs), and finds for each different answer the ones that explain it. No
difference was left without a reason.

The official tests are the 25 in [`TrieTests`](https://github.com/ethereum/tests/tree/c67e485ff8b5be9abc8ad15345ec21aa22e290d9/TrieTests)
that are about roots: `trietest`, `trieanyorder`, their variants with hashed keys, and `hex_encoded_securetrie_test`.
`trietestnextprev` is left out, since it is about finding the next key. The proofs from the mainnet are answers of a
public node to `eth_getProof` for seven accounts and fifteen storage slots in block 26,678,239. The state root comes
from the block's header, whose hash was compared with that of another public node.

<details>
<summary><b>Forty-one planted bugs, and the build refused each of them</b></summary>

A contract can be proved and still say too little. As a check on that, these bugs were planted one at a time:

- an empty proof is accepted for any root
- the hash of the first node isn't checked
- nodes that are left over are accepted
- a node of fewer than 32 bytes may be named by its hash
- the hash of a later node isn't checked
- the key starts again at each node
- any value counts as the same as none
- a right proof of absence is refused
- the bits before a key may be wrong
- the four unused bits before a key may be anything
- a link may be a string of 31 bytes
- a node inside another one may have 32 bytes
- a third item in a leaf is ignored
- a leaf gives its value to every longer key
- an extension may have an empty key
- an extension with another key is followed
- a branch gives the child to the right
- a branch without a value has an empty one
- an 18th item in a branch is ignored
- bytes after a node are ignored
- the node of an empty trie is refused
- a made proof lacks nodes of 32 bytes
- a made proof has the child of an extension with another key
- a made proof has a node with one nibble too many
- a made proof lacks the root node
- the builder takes the same key twice
- the builder takes keys in falling order
- 16 counts as a nibble
- a branch has a blank too many between two children
- a branch stays open that the next key doesn't reach
- a branch loses its value at its next child
- a key that the next one starts with loses its value
- a new branch lacks the blanks before its first child
- a refused key still changes the value
- the builder forgets the branches at each key
- one byte of the root of an empty trie is wrong
- a closed branch has a blank too few
- a closed branch has an empty extension above it
- a leaf of the builder has the flag of an extension
- a node of 32 bytes is put inside another one
- a branch has 15 children

Some proofs name the steps of the code, so a build also refuses a change there that does no harm. Each bug was
therefore read against its contract too, and breaks it.

</details>

## Benchmarks

The lower the better. `Rust` is `alloy-trie` 0.9.9, compiled by rustc 1.100 with LTO. Rattle always uses AVX2, and the
last column lets Rust do that too. Keys are hashes, and values have 104 bytes.

| What | This library | Rust | Rust with AVX2 |
|:--|--:|--:|--:|
| Root of 16 entries, one at a time | 30.3 µs | 23.9 µs | 24.5 µs |
| Root of 1,000 entries | 1.88 ms | 1.42 ms | 1.46 ms |
| Root of 30,000 entries | 56.1 ms | 42.2 ms | 43.3 ms |
| Make a proof from 16 entries | 37.8 µs | 24.9 µs | 25.6 µs |
| Make a proof from 1,000 entries | 2.10 ms | 1.44 ms | 1.48 ms |
| Make a proof from 30,000 entries | 65.7 ms | 42.7 ms | 43.8 ms |
| Check a proof from 16 entries, 4 nodes | 3.8 µs | 4.4 µs | 4.5 µs |
| Check a proof from 1,000 entries, 4 nodes | 5.6 µs | 6.6 µs | 6.8 µs |
| Check a proof from 30,000 entries, 6 nodes | 9.3 µs | 10.8 µs | 11.0 µs |

These are the best of 72 runs on a shared cloud machine (Intel Xeon at 2.2 GHz) that others used at the same time. The
three programs took turns. Small differences mean little. For a made proof, the crate goes through all entries with a
`ProofRetainer`. `bazel run //bench` and `cargo run --release` in `bench/rust` time the same source.

## FAQ

### What is a Merkle Patricia trie?

A tree in which the way from the root to a value spells its key, and each node names those below it by their hashes. So
the root's hash fixes everything in the tree. Ethereum's
[page](https://ethereum.org/developers/docs/data-structures-and-encoding/patricia-merkle-trie/) explains it.

### Does this mean that a light client can trust a proof?

It can trust that the value is the one in the trie with this root, as long as Keccak-256 holds. Whether the root is the
right one is another question, which the light client has to answer first.

### Is it ready for production?

No. Rattle is a research preview, and this code has had no security audit and has no users yet.

### Can I use it from Rust or C?

No. Rattle looks like Rust, but it's a language of its own, and there is no C interface. Use `alloy-trie` there.

### Do I have to read the proofs?

No. Each build checks them, and refuses a proof with a hole or with an axiom that the build file doesn't list. None
is listed here. Read the contracts in `src` and the definitions in `specs`.

### What happens if I change the code?

The build fails until the proofs fit again. `bazel run //proof:proof.dev` is faster than a build and lists the goals of
that package that are open, but it gives no verdict.

### Why is there no CI badge?

There is no CI. Checking the proofs needs a large machine, so each version is built and tested on a Linux machine
before it is pushed.

## Security

Nobody has audited this code. If you think that you have found a security bug, please report it
[privately](https://github.com/jiayaoqijia/alloy-trie-rattle/security/advisories/new), and not in a public issue.
[SECURITY.md](SECURITY.md) says what counts as one. A contract that is proved but says the wrong thing does.

## Contributing

Issues and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) says what a change needs.

## License and credits

alloy-trie-rattle is free software under the [GNU General Public License, version 3](LICENSE). You may use, study,
change and share it. If you distribute a program that contains it, that program has to be under a compatible license,
with its source.

| Files | From |
|:--|:--|
| `proof`, `builder`, `alloy_trie`, `example`, `tests`, `bench`, `trie/specs/Lemmas/Tree.antt` | New |
| `trie`, `keccak` | [evm-rattle](https://github.com/jiayaoqijia/evm-rattle), by the same author, with small additions |
| `alloy_rlp`, `word` | [alloy-rlp-rattle](https://github.com/jiayaoqijia/alloy-rlp-rattle), by the same author, unchanged |

The interface follows [`alloy-trie`](https://github.com/alloy-rs/trie) by the Alloy contributors, which is under the MIT
or Apache-2.0 license, as you choose. The trie comes from Gavin Wood's Yellow Paper. None of them has a part in this
library. [THIRD_PARTY.md](THIRD_PARTY.md) says what comes from where, with the commits.
