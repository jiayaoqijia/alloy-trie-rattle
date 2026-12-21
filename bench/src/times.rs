// Copyright 2026 The alloy-trie-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

// Times roots, made proofs and checked ones. This file also compiles against the Rust crate `alloy-trie`, with which it
// compares: `library` is this library's part here, and the crate's in bench/rust.

use crate::library::{check, hash, prepare, prove, root, target};
use std::hint::black_box;
use std::time::Instant;

fn line(name: &str, best: u64, rounds: u64) {
    let hundredths = best / 10 / rounds;
    println!("{:<44} {:>8}.{:02} us", name, hundredths / 100, hundredths % 100);
}

// The best of 9 runs of `rounds` calls.
macro_rules! time {
    ($name:expr, $rounds:expr, $body:expr) => {{
        let rounds: u64 = $rounds;
        let mut best = u64::MAX;
        for _ in 0..9 {
            let start = Instant::now();
            for _ in 0..rounds {
                $body;
            }
            best = best.min(start.elapsed().as_nanos() as u64);
        }
        line($name, best, rounds);
    }};
}

fn size(name: &str, count: u64, rounds: u64) {
    // Hashed keys, and values as long as an account's
    let mut pairs: Vec<([u8; 32], Vec<u8>)> = Vec::new();
    for i in 0..count {
        pairs.push((hash(&i.to_be_bytes()), vec![(i % 251) as u8 + 1; 104]));
    }
    pairs.sort_unstable();
    let middle = pairs[(count / 2) as usize].clone();
    let trie = black_box(prepare(&pairs));
    let key = black_box(target(&middle.0));
    let value = black_box(middle.1);

    let start = root(&trie);
    let proof = prove(&trie, &key);
    assert!(check(&start, &key, &value, &proof));
    println!("{}, {} nodes in a proof", name, proof.len());
    time!("  root, one entry at a time", rounds, {
        black_box(root(black_box(&trie)));
    });
    time!("  make a proof from all entries", rounds, {
        black_box(prove(black_box(&trie), &key));
    });
    time!("  check a proof", 2_000, {
        black_box(check(&start, &key, &value, black_box(&proof)));
    });
}

pub fn all() {
    size("16 entries", 16, 500);
    size("1,000 entries", 1_000, 20);
    size("30,000 entries", 30_000, 1);
}
