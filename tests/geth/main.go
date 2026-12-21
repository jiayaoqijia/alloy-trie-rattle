// Copyright 2026 The alloy-trie-rattle Authors
// SPDX-License-Identifier: GPL-3.0-only

// Answers the cases of tests/cases/cases.py with go-ethereum's package trie, one line for each. A line is `skip` where
// it has no answer: for keys with an odd count of nibbles.
package main

import (
	"bufio"
	"bytes"
	"encoding/hex"
	"errors"
	"fmt"
	"os"
	"strings"

	"github.com/ethereum/go-ethereum/common"
	"github.com/ethereum/go-ethereum/core/rawdb"
	"github.com/ethereum/go-ethereum/core/types"
	"github.com/ethereum/go-ethereum/crypto"
	"github.com/ethereum/go-ethereum/trie"
	"github.com/ethereum/go-ethereum/triedb"
)

// The nodes of a proof, in the order in which Prove writes them
type nodes struct {
	list   [][]byte
	byHash map[string][]byte
}

func (n *nodes) Put(key, value []byte) error {
	n.list = append(n.list, common.CopyBytes(value))
	return nil
}

func (n *nodes) Delete([]byte) error { return errors.New("no deletion") }

func (n *nodes) Has(key []byte) (bool, error) { return n.byHash[string(key)] != nil, nil }

func (n *nodes) Get(key []byte) ([]byte, error) {
	if node, ok := n.byHash[string(key)]; ok {
		return node, nil
	}
	return nil, errors.New("not in the proof")
}

func key(text string) ([]byte, bool) {
	if text == "-" {
		return []byte{}, true
	}
	out, err := hex.DecodeString(text)
	return out, err == nil
}

func build(text string) (*trie.Trie, bool) {
	t := trie.NewEmpty(triedb.NewDatabase(rawdb.NewMemoryDatabase(), nil))
	if text == "-" {
		return t, true
	}
	for _, entry := range strings.Split(text, ",") {
		path, value, _ := strings.Cut(entry, ":")
		k, ok := key(path)
		if !ok {
			return nil, false
		}
		v, _ := hex.DecodeString(value)
		if err := t.Update(k, v); err != nil {
			panic(err)
		}
	}
	return t, true
}

func answer(line string) (text string) {
	defer func() {
		if recover() != nil {
			text = "panic"
		}
	}()
	words := strings.Split(line, " ")
	switch words[0] {
	case "root":
		t, ok := build(words[1])
		if !ok {
			return "skip"
		}
		return hex.EncodeToString(t.Hash().Bytes())
	case "prove":
		k, ok := key(words[1])
		if !ok {
			return "skip"
		}
		t, ok := build(words[2])
		if !ok {
			return "skip"
		}
		t.Hash()
		var found nodes
		if err := t.Prove(k, &found); err != nil {
			panic(err)
		}
		if len(found.list) == 0 {
			return "-"
		}
		for _, node := range found.list {
			text += "." + hex.EncodeToString(node)
		}
		return text
	default:
		k, ok := key(words[2])
		if !ok {
			return "skip"
		}
		found := nodes{byHash: map[string][]byte{}}
		if words[4] != "-" {
			for _, it := range strings.Split(words[4][1:], ".") {
				node, _ := hex.DecodeString(it)
				found.byHash[string(crypto.Keccak256(node))] = node
			}
		}
		value, err := trie.VerifyProof(common.HexToHash(words[1]), k, &found)
		if err != nil {
			return "no"
		}
		if words[3] == "none" {
			if value == nil {
				return "yes"
			}
			return "no"
		}
		expected, _ := hex.DecodeString(words[3][1:])
		if value != nil && bytes.Equal(value, expected) {
			return "yes"
		}
		return "no"
	}
}

func main() {
	if types.EmptyRootHash != crypto.Keccak256Hash([]byte{0x80}) {
		panic("another empty root")
	}
	in := bufio.NewReaderSize(os.Stdin, 1<<20)
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()
	for {
		line, err := in.ReadString('\n')
		if err != nil {
			return
		}
		fmt.Fprintln(out, answer(strings.TrimSuffix(line, "\n")))
	}
}
