// Copyright 2026 The alloy-trie-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

use alloy_primitives::{keccak256, Bytes, B256};
use alloy_trie::{proof::verify_proof, proof::ProofRetainer, HashBuilder, Nibbles};

pub fn hash(data: &[u8]) -> [u8; 32] {
    keccak256(data).0
}

pub fn target(key: &[u8; 32]) -> Nibbles {
    Nibbles::unpack(key)
}

pub fn prepare(pairs: &[([u8; 32], Vec<u8>)]) -> Vec<(Nibbles, Vec<u8>)> {
    pairs.iter().map(|(key, value)| (target(key), value.clone())).collect()
}

fn build(trie: &[(Nibbles, Vec<u8>)], mut builder: HashBuilder) -> HashBuilder {
    for (key, value) in trie {
        builder.add_leaf(*key, value);
    }
    builder
}

pub fn root(trie: &[(Nibbles, Vec<u8>)]) -> [u8; 32] {
    build(trie, HashBuilder::default()).root().0
}

pub fn prove(trie: &[(Nibbles, Vec<u8>)], key: &Nibbles) -> Vec<Bytes> {
    let mut builder = build(trie, HashBuilder::default().with_proof_retainer(ProofRetainer::new(vec![*key])));
    builder.root();
    builder.take_proof_nodes().matching_nodes_sorted(key).into_iter().map(|(_, node)| node).collect()
}

pub fn check(root: &[u8; 32], key: &Nibbles, value: &Vec<u8>, proof: &Vec<Bytes>) -> bool {
    verify_proof(B256::from(*root), *key, Some(value.clone()), proof).is_ok()
}
