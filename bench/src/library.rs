// Copyright 2026 The alloy-trie-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

pub fn hash(data: &[u8]) -> [u8; 32] {
    keccak::keccak256(data)
}

pub fn target(key: &[u8; 32]) -> Vec<u8> {
    alloy_trie::nibbles(key)
}

pub fn prepare(pairs: &Vec<([u8; 32], Vec<u8>)>) -> Vec<alloy_trie::Entry> {
    let mut out = Vec::new();
    for pair in pairs {
        out.push(alloy_trie::Entry { path: target(&pair.0), value: pair.1.clone() });
    }
    out
}

pub fn root(trie: &Vec<alloy_trie::Entry>) -> [u8; 32] {
    let mut builder = alloy_trie::HashBuilder::new();
    for entry in trie {
        assert!(builder.add_leaf(&entry.path, &entry.value).is_ok());
    }
    builder.root()
}

pub fn prove(trie: &Vec<alloy_trie::Entry>, key: &Vec<u8>) -> Vec<Vec<u8>> {
    alloy_trie::prove(trie, key)
}

pub fn check(root: &[u8; 32], key: &Vec<u8>, value: &Vec<u8>, proof: &Vec<Vec<u8>>) -> bool {
    alloy_trie::verify_proof(root, key, Some(&value[..]), proof).is_ok()
}
