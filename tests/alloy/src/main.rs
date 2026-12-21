// Copyright 2026 The alloy-trie-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

//! Answers the cases of `tests/cases/cases.py` with the Rust crate `alloy-trie`, one line for each. A line is `skip`
//! where the crate has no answer: for keys that are prefixes of each other, and for those of more than 64 nibbles.

use alloy_primitives::{hex, Bytes, B256};
use alloy_trie::{proof::verify_proof, proof::ProofRetainer, HashBuilder, Nibbles};
use std::io::{BufRead, Write};

fn key(text: &str) -> Option<Nibbles> {
    let digits: Vec<u8> = if text == "-" { vec![] } else { text.bytes().map(|it| (it as char).to_digit(16).unwrap() as u8).collect() };
    (digits.len() <= 64).then(|| Nibbles::from_nibbles(&digits))
}

fn entries(text: &str) -> Option<Vec<(Nibbles, Vec<u8>)>> {
    if text == "-" {
        return Some(vec![]);
    }
    let mut out = vec![];
    for entry in text.split(',') {
        let (path, value) = entry.split_once(':').unwrap();
        out.push((key(if path.is_empty() { "-" } else { path })?, hex::decode(value).unwrap()));
    }
    let prefixes = out.windows(2).any(|it| it[1].0.starts_with(&it[0].0));
    (!prefixes).then_some(out)
}

fn answer(line: &str) -> Option<String> {
    let words: Vec<&str> = line.split(' ').collect();
    match words[0] {
        "root" => {
            let mut builder = HashBuilder::default();
            for (path, value) in entries(words[1])? {
                builder.add_leaf(path, &value);
            }
            Some(hex::encode(builder.root()))
        }
        "prove" => {
            let target = key(words[1])?;
            let mut builder = HashBuilder::default().with_proof_retainer(ProofRetainer::new(vec![target]));
            for (path, value) in entries(words[2])? {
                builder.add_leaf(path, &value);
            }
            builder.root();
            let nodes = builder.take_proof_nodes().matching_nodes_sorted(&target);
            Some(nodes.iter().map(|(_, node)| format!(".{}", hex::encode(node))).collect())
        }
        _ => {
            let root = B256::from_slice(&hex::decode(words[1]).unwrap());
            let expected = words[3].strip_prefix('=').map(|it| hex::decode(it).unwrap());
            let nodes: Vec<Bytes> = if words[4] == "-" {
                vec![]
            } else {
                words[4][1..].split('.').map(|it| hex::decode(it).unwrap().into()).collect()
            };
            Some(if verify_proof(root, key(words[2])?, expected, &nodes).is_ok() { "yes" } else { "no" }.into())
        }
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    let mut out = std::io::BufWriter::new(std::io::stdout().lock());
    for line in std::io::stdin().lock().lines() {
        let line = line.unwrap();
        let text = match std::panic::catch_unwind(|| answer(&line)) {
            Ok(Some(text)) => text,
            Ok(None) => "skip".into(),
            Err(_) => "panic".into(),
        };
        writeln!(out, "{text}").unwrap();
    }
}
