# What the proofs show

Rattle checks a proof about each program that it builds. This page says what the proofs here claim, what they rest on
and what they leave open. Rattle's own [threat
model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
has the details.

## What is proved

**An accepted proof means what it says.** Take the root of some entries, whose keys are made of nibbles and differ, and
whose values aren't empty. If `verify_proof` accepts a value for a key, then the entries have that value for it. If it
accepts that there is none, then they have none. The other case is a `Collision`: a node of the proof, and a node of
the proof that the entries themselves give for this key, which differ and have the same Keccak-256 hash.

- The theorem is `sound` in [`proof/specs/Laws.antt`](proof/specs/Laws.antt), and the contract of `verify_proof` in
  [`proof/src/verify.rt`](proof/src/verify.rt) says the same of the function.
- A proof without nodes counts as the one node `0x80`, the encoding of an empty trie.
- No axiom says anything about Keccak-256. The functions compute it, and the theorem names the collision.

**A refusal is right too.** If `verify_proof` gives an error, then the nodes don't prove the value by the definition
`Proves` in [`proof/specs/Lib.antt`](proof/specs/Lib.antt). `proven_value` finds the only answer that they prove, or
none.

**Every key has a proof.** `prove` gives nodes that prove what the entries have for the key. So `verify_proof` accepts
them, which the [example](example/src/main.rt) has as a contract.

**Roots are those of the definition.** `root` gives `specs.root` of [`trie/specs/Lib.antt`](trie/specs/Lib.antt).
`HashBuilder::root` gives the same for the entries that it took, whether or not their values are empty. `add_leaf`
takes a key if and only if it's made of nibbles and comes after all earlier ones.

**The functions never panic, and always end.** The check of a proof is a loop, so it needs no more stack for a longer
proof. `root` and `prove` call themselves, at most once for each nibble of the longest key, plus one.

**Every program that Bazel builds here has no undefined behaviour, whatever its input.** Those are the ones in
`example`, `tests/answers` and `bench`. None reads or writes out of bounds, or uses freed or uninitialised memory.

- The proof covers a program with every crate below it, and with Rattle's standard library.
- It reaches down to the x86-64 executable.
- No crate uses `unsafe` or calls foreign code. None sets `proved = False`, lists modules as `unproved` or adds an
  axiom.

A program of yours that uses the library needs its own build, and gets its own proof.

## What is not proved

| Question | What there is instead |
|:--|:--|
| Are the definitions those of Ethereum? | Tested, with the official tests, with alloy-trie and go-ethereum, and with proofs from the mainnet |
| Is a collision of Keccak-256 hard to find? | Nothing is claimed. The world believes so |
| Is the root the right one? | Nothing. The caller has to know it, for example from a block header |
| Is the value what the caller thinks, such as an account's RLP? | Nothing. It is a string of bytes here |
| Is a node right that lies inside another one, but not on the key's way? | It isn't looked at, only that it is a list of fewer than 32 bytes. The theorem holds all the same |
| What do the functions do if two entries have the same key, or a value is empty? | `root` follows its definition. The theorems about single values don't apply |
| Which error does a refused proof get? | The contracts say only that there is one |
| How long does it take, and how much memory? | [Benchmarks](README.md#benchmarks), and nothing is proved |
| Does it behave as the Rust crate does? | [Not always](README.md#what-differs). The contracts say nothing of the crate |
| Can a program run out of memory or stack? | Nothing. Either one ends the program, and the theorem allows that |

## What the proofs rest on

- **The definitions.** If one had a rule of the trie wrong, the code would follow the wrong rule, and the proofs would
  hold. Against that, the proof checker computes known digests from the definition of Keccak-256, in
  [`keccak/proofs/Checks.antt`](keccak/proofs/Checks.antt), and published examples from that of RLP, in
  [`alloy_rlp/proofs/Checks.antt`](alloy_rlp/proofs/Checks.antt). For the trie there are the tests.
- **What `Entries` says.** A caller has to show it to use the contracts of `verify_proof` and `prove` for some entries.
- **AnTT**, which checks the proofs. It is new.
- **Rattle's front end**, which turns the source into the form that the proofs are about. It isn't proved correct, and
  is known to compile some programs wrongly. Such a program still gets its proof, but of something other than what the
  source says. The tests run a program that was proved, so they would show a wrong result.
- **The definitions of Rattle**: what that form means, the logic, and the contracts of the standard library.
- **The machine model**: an x86-64-v3 processor and Linux, as Rattle describes them.
- **The build**: Rattle's own executable, Bazel and its caches.

## Known problems

- Rattle is a research preview. Its authors list known holes, such as stale proof caches, and expect more.
- The proofs were checked with commit `3237c1496` of Rattle only, and on one kind of machine.
- The last check used Bazel's cache from earlier builds.

## Check it yourself

The [quickstart](README.md#quickstart) has the steps. Trust Bazel's exit status: `bazel build //...` ends with 0 only
if every proof was accepted. If any axiom was used, Rattle prints it and lists it in `NAME.verdict.axioms`. There
should be none.
