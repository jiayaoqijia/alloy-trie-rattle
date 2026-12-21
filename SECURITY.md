# Security

Proofs come from the network, so they may come from an attacker. A proof that is accepted for a value that the trie
doesn't have is a security bug here, and so is a right one that is refused.

**Don't use this library in production.** It is a research project, nobody has audited it, and only the newest commit on
`main` gets fixes.

## Report a bug

Please report security bugs [privately on
GitHub](https://github.com/jiayaoqijia/alloy-trie-rattle/security/advisories/new), and not in a public issue. Say which
commit you used, and give the input or the code that shows the bug.

These count as security bugs:

- Undefined behaviour in a program that Rattle has verified, such as a read outside an array.
- A result that breaks a function's contract, or that the Yellow Paper doesn't give.
- A contract that is proved but says the wrong thing or too little, or a proof that rests on an axiom.

These are known, so they need no report:

- Whoever can choose the root can prove anything. Take it from a source that you trust.
- The proofs say nothing about time, memory use or timing attacks. Checking a proof takes time and memory in proportion
  to its size, so limit how long a proof from a stranger may be.
- `root` and `prove` call themselves for each nibble of a key. Limit the length of keys that come from outside.
  `verify_proof` and `HashBuilder` don't.
- Entries with equal keys or empty values aren't refused by `root` and `prove`.
- A program can end because it has no stack or heap left.

The [differences](README.md#what-differs) from other implementations are known too. If you find one that isn't in that
list, please report it.

[RustSec](https://rustsec.org) lists no advisory for the Rust crate `alloy-trie` (looked up on 2026-12-21).

Bugs in the compiler, the proof checker or the standard library belong to
[Rattle](https://github.com/anthropics/rattle).
