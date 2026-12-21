// Copyright 2026 The alloy-trie-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

// Answers the cases of tests/cases/cases.py, in the file named on the command line, with this library. One line for each.
// `root` is computed in two ways, from all entries at once and one at a time, and its line is `differ` if they differ.

use alloy_trie::{prove, root, verify_proof, Entry, HashBuilder};

fn digit(byte: u8) -> u8 {
    if byte < b'a' { byte - b'0' } else { byte - b'a' + 10 }
}

/// Nibbles, one digit each
fn nibbles(digits: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    if digits != b"-" {
        for &it in digits {
            out.push(digit(it));
        }
    }
    out
}

/// The bytes of an even count of digits
fn bytes(digits: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    let mut i = 0;
    while i + 1 < digits.len() {
        out.push(digit(digits[i]) * 16 + digit(digits[i + 1]));
        i += 2;
    }
    out
}

/// The parts between these separators
fn parts(text: &[u8], separator: u8) -> Vec<Vec<u8>> {
    let mut out = Vec::new();
    let mut part = Vec::new();
    for &it in text {
        if it == separator {
            out.push(part);
            part = Vec::new();
        } else {
            part.push(it);
        }
    }
    out.push(part);
    out
}

fn entries(text: &[u8]) -> Vec<Entry> {
    let mut out = Vec::new();
    if text != b"-" {
        for entry in &parts(text, b',') {
            let sides = parts(entry, b':');
            out.push(Entry { path: nibbles(&sides[0]), value: bytes(&sides[1]) });
        }
    }
    out
}

fn show(out: &mut Vec<u8>, data: &[u8]) {
    let digits = b"0123456789abcdef";
    for &byte in data {
        out.push(digits[(byte / 16) as usize]);
        out.push(digits[(byte % 16) as usize]);
    }
}

fn answer(out: &mut Vec<u8>, line: &[u8]) {
    let words = parts(line, b' ');
    if words[0] == b"root" {
        let given = entries(&words[1]);
        let at_once = root(&given);
        let mut builder = HashBuilder::new();
        let mut in_order = true;
        for entry in &given {
            if builder.add_leaf(&entry.path, &entry.value).is_err() {
                in_order = false;
            }
        }
        if in_order && builder.root() == at_once {
            show(out, &at_once);
        } else {
            out.extend_from_slice(b"differ");
        }
    } else if words[0] == b"prove" {
        for node in &prove(&entries(&words[2]), &nibbles(&words[1])) {
            out.push(b'.');
            show(out, node);
        }
    } else {
        let mut start = [0; 32];
        start.copy_from_slice(&bytes(&words[1]));
        let mut nodes = Vec::new();
        if words[4] != b"-" {
            for node in &parts(&words[4][1..], b'.') {
                nodes.push(bytes(node));
            }
        }
        let is_none = words[3] == b"none";
        let value = if is_none { Vec::new() } else { bytes(&words[3][1..]) };
        let expected = if is_none { None } else { Some(&value[..]) };
        let accepted = verify_proof(&start, &nibbles(&words[2]), expected, &nodes).is_ok();
        out.extend_from_slice(if accepted { b"yes" } else { b"no" });
    }
}

fn main() {
    let path = match std::env::args().nth(1) {
        Some(path) => path,
        None => {
            println!("name the file with the cases");
            std::process::exit(2);
        }
    };
    let data = match std::fs::read(&path) {
        Ok(data) => data,
        Err(_) => {
            println!("cannot read {}", path);
            std::process::exit(2);
        }
    };
    let mut out = Vec::new();
    let mut line = Vec::new();
    for &byte in &data {
        if byte == b'\n' {
            answer(&mut out, &line);
            line.clear();
            println!("{}", String::from_utf8_lossy(&out));
            out.clear();
        } else {
            line.push(byte);
        }
    }
}
