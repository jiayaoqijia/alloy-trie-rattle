#!/usr/bin/env bash
# Copyright 2026 The alloy-trie-rattle Authors
# SPDX-License-Identifier: GPL-3.0-only
#
# Compares this library with alloy-trie and go-ethereum, and checks the official trie tests and proofs from the mainnet.
#
#   tests/run.sh [SEED [COUNT]]     COUNT is how many random tries to make, 1,000 unless given
#
# It needs bazel, cargo, go, python3 and curl, and writes to tests/vectors. It ends with 0 if every root is right, every
# proof gets the right answer, and every difference between the three has a reason that compare.py knows.

set -euo pipefail
cd "$(dirname "$0")/.."
seed=${1:-1}
count=${2:-1000}
cases=$PWD/tests/cases
out=$PWD/tests/vectors
mkdir -p "$out/official"

official=https://raw.githubusercontent.com/ethereum/tests/c67e485ff8b5be9abc8ad15345ec21aa22e290d9/TrieTests
cat > "$out/official/sums" <<'SUMS'
487f9e1e404e46dc0a54d526b14927d3a5ba90f7f52625e7d49cd170974ce9ff  hex_encoded_securetrie_test.json
92404d5c2076524e62f02e9657a684aa0561067d49f3b489b78b5033c6fc3e2d  trieanyorder.json
acba24dcef034b8ddd78d4ba8e716468854bac1a5ac886cc806c93f1c93f1ed4  trieanyorder_secureTrie.json
0ce5e1151210958edf47911b332fe188696d741f9f44b1a471ee62bc666c1f0f  trietest.json
98b76fd92fed69cb449d7a555cdb3eb397e7179614857de1289de2f63ac8e77a  trietest_secureTrie.json
SUMS
(
  cd "$out/official"
  while read -r _ name; do
    [ -f "$name" ] || curl -sSfO "$official/$name"
  done < sums
  sha256sum --quiet -c sums
)

bazel build //tests/answers
(cd tests/alloy && cargo build --release)
(cd tests/geth && go build -o "$out/geth-answers" .)

# Lets all three programs answer the cases in $out/NAME.txt.
answer() {
  bazel-bin/tests/answers/answers "$out/$1.txt" > "$out/$1.rattle"
  tests/alloy/target/release/alloy-answers < "$out/$1.txt" > "$out/$1.alloy"
  "$out/geth-answers" < "$out/$1.txt" > "$out/$1.geth"
}
compare() {
  echo "== $1"
  answer "$1"
  python3 "$cases/compare.py" "$out/$1".{txt,rattle,alloy,geth}
}

python3 -I "$cases/official.py" cases "$out/official" > "$out/official.txt"
compare official
python3 -I "$cases/official.py" check "$out/official" "$out/official.rattle"
python3 -I "$cases/mainnet.py" cases tests/mainnet.json > "$out/mainnet.txt"
compare mainnet
python3 -I "$cases/mainnet.py" check tests/mainnet.json "$out/mainnet.rattle"
python3 "$cases/cases.py" tries "$seed" "$count" > "$out/tries.txt"
compare tries
python3 "$cases/cases.py" proofs "$seed" "$out/tries.txt" "$out/tries.geth" "$out/tries.alloy" > "$out/proofs.txt"
compare proofs
